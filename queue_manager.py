
from collections import deque
from datetime import datetime
import threading

import database
import secrets
import hashlib
import hmac


class QueueManager:

    def __init__(self):

        self.priority_queue = deque()
        self.normal_queue = deque()
        self.all_tokens = {}

        self.currently_serving = None

        self.lock = threading.Lock()
        self.token_counter = 1
        self.average_service_time = 5

        database.initialize_database()
        self.load_existing_data()

    # Calculate average service duration from completed customers
    def _calculate_average_service_time_unlocked(self):

        durations = []

        for token in self.all_tokens.values():

            started_at = token.get("started_at")
            completed_at = token.get("completed_at")

            if not started_at or not completed_at:
                continue

            try:
                start = datetime.fromisoformat(started_at)
                end = datetime.fromisoformat(completed_at)

                duration = (end - start).total_seconds() / 60

                if duration >= 0:
                    durations.append(duration)

            except (ValueError, TypeError):
                continue

        if durations:
            self.average_service_time = sum(durations) / len(durations)
        else:
            self.average_service_time = 5

        return round(self.average_service_time, 2)

    # Restore previously saved customers
    def load_existing_data(self):

        customers = database.get_all_customers()

        with self.lock:

            for row in customers:

                token = {
                    "token": row["token"],
                    "customer": row["customer_name"],
                    "service": row["service"],
                    "priority": bool(row["priority"]),
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "started_at": row.get("started_at"),
                    "completed_at": row.get("completed_at")
                }

                self.all_tokens[token["token"]] = token

                if token["status"] == "Waiting":

                    if token["priority"]:
                        self.priority_queue.append(token["token"])
                    else:
                        self.normal_queue.append(token["token"])

                elif token["status"] == "Serving":

                    if self.currently_serving is None:
                        self.currently_serving = token["token"]

            highest_number = 0

            for token_id in self.all_tokens:

                try:
                    number = int(token_id.replace("QL", ""))
                    highest_number = max(highest_number, number)

                except ValueError:
                    pass

            self.token_counter = highest_number + 1

            self._calculate_average_service_time_unlocked()

        print("Existing QueueLess data loaded successfully!")

    # Calculate queue position
    def _get_position_unlocked(self, token_id):

        position = 1

        for current_token in self.priority_queue:

            if current_token == token_id:
                return position

            position += 1

        for current_token in self.normal_queue:

            if current_token == token_id:
                return position

            position += 1

        return None

    # Estimate remaining time for the current customer
    def _get_current_remaining_time_unlocked(self):

        if self.currently_serving is None:
            return 0

        token = self.all_tokens[self.currently_serving]
        started_at = token.get("started_at")

        if not started_at:
            return self.average_service_time

        try:
            start = datetime.fromisoformat(started_at)

            elapsed = (
                datetime.now() - start
            ).total_seconds() / 60

            return max(0, self.average_service_time - elapsed)

        except (ValueError, TypeError):
            return self.average_service_time

    # Calculate estimated waiting time
    def _get_wait_time_unlocked(self, token_id):

        position = self._get_position_unlocked(token_id)

        if position is None:
            return None

        customers_ahead = position - 1

        estimated_wait = (
            customers_ahead * self.average_service_time
        )

        if self.currently_serving is not None:
            estimated_wait += self._get_current_remaining_time_unlocked()

        return round(estimated_wait, 1)

    # Generate a new token
        # Generate a new token
    def generate_token(self, customer, service, priority=False):
        with self.lock:
            token_id = f"QL{self.token_counter:03d}"
            self.token_counter += 1

            cancel_secret = secrets.token_urlsafe(24)

            cancel_secret_hash = hashlib.sha256(
                cancel_secret.encode("utf-8")
            ).hexdigest()

            token = {
                "token": token_id,
                "customer": customer,
                "service": service,
                "priority": bool(priority),
                "status": "Waiting",
                "created_at": datetime.now().isoformat(),
                "started_at": None,
                "completed_at": None
            }

            database.save_customer(token, cancel_secret_hash)

            self.all_tokens[token_id] = token

            if priority:
                self.priority_queue.append(token_id)
            else:
                self.normal_queue.append(token_id)

            return {
                "token": token,
                "cancel_secret": cancel_secret
            }

    # Get queue position
    def get_position(self, token_id):

        with self.lock:
            return self._get_position_unlocked(token_id)

    # Get token status
    def get_token_status(self, token_id):

        with self.lock:

            token = self.all_tokens.get(token_id)

            if not token:
                return {"error": "Token not found"}

            result = token.copy()

            if token["status"] == "Serving":

                result["position"] = 0
                result["estimated_wait_minutes"] = 0

            elif token["status"] == "Waiting":

                result["position"] = self._get_position_unlocked(token_id)

                result["estimated_wait_minutes"] = (
                    self._get_wait_time_unlocked(token_id)
                )

            else:

                result["position"] = None
                result["estimated_wait_minutes"] = None

            result["average_service_time"] = round(
                self.average_service_time, 2
            )

            return result

        # Cancel a waiting token
    def cancel_token(self, token_id, cancel_secret):
        with self.lock:
            token = self.all_tokens.get(token_id)

            if not token:
                return {"error": "Invalid token or cancellation code"}

            if not isinstance(cancel_secret, str) or not cancel_secret:
                return {"error": "Invalid token or cancellation code"}

            stored_hash = database.get_cancel_secret_hash(token_id)

            supplied_hash = hashlib.sha256(
                cancel_secret.encode("utf-8")
            ).hexdigest()

            if not stored_hash or not hmac.compare_digest(
                stored_hash,
                supplied_hash
            ):
                return {"error": "Invalid token or cancellation code"}

            if token["status"] != "Waiting":
                return {
                    "error": "Only waiting tokens can be cancelled"
                }

            if token["priority"]:
                self.priority_queue.remove(token_id)
            else:
                self.normal_queue.remove(token_id)

            token["status"] = "Cancelled"

            database.update_customer_status(token_id, "Cancelled")

            return {
                "message": f"Token {token_id} cancelled successfully"
            }

    # Call next customer
    def call_next_customer(self):

        with self.lock:

            if self.currently_serving is not None:

                return {
                    "error": "Please complete the current service first"
                }

            if self.priority_queue:
                token_id = self.priority_queue.popleft()

            elif self.normal_queue:
                token_id = self.normal_queue.popleft()

            else:
                return {"error": "No customers waiting"}

            token = self.all_tokens[token_id]

            database.update_customer_status(token_id, "Serving")

            saved_customer = database.get_customer(token_id)

            token["status"] = "Serving"
            token["started_at"] = saved_customer["started_at"]

            self.currently_serving = token_id

            return {
                "message": "Next customer called successfully",
                "customer": token
            }

    # Complete current service and record completion time
    def complete_current_customer(self):

        with self.lock:

            if self.currently_serving is None:

                return {
                    "error": "No customer is currently being served"
                }

            token_id = self.currently_serving
            token = self.all_tokens[token_id]

            database.update_customer_status(token_id, "Completed")

            saved_customer = database.get_customer(token_id)

            token["status"] = "Completed"
            token["completed_at"] = saved_customer["completed_at"]
            token["started_at"] = saved_customer["started_at"]

            self.currently_serving = None

            self._calculate_average_service_time_unlocked()

            return {
                "message": f"Service completed for {token_id}",
                "customer": token,
                "average_service_time": round(
                    self.average_service_time, 2
                )
            }

    # Get all waiting customers
    def get_all_waiting(self):

        with self.lock:

            waiting_customers = []

            ordered_queue = (
                list(self.priority_queue) +
                list(self.normal_queue)
            )

            for position, token_id in enumerate(ordered_queue, start=1):

                token = self.all_tokens[token_id].copy()

                token["position"] = position

                token["estimated_wait_minutes"] = (
                    self._get_wait_time_unlocked(token_id)
                )

                waiting_customers.append(token)

            return waiting_customers

    # Get currently serving customer
    def get_current_customer(self):

        with self.lock:

            if self.currently_serving is None:
                return None

            return self.all_tokens[self.currently_serving].copy()

    # Get queue summary
    def get_queue_summary(self):

        with self.lock:

            return {
                "total_customers": len(self.all_tokens),
                "waiting_customers": (
                    len(self.priority_queue) +
                    len(self.normal_queue)
                ),
                "currently_serving": self.currently_serving
            }

    # Get queue analytics
    def get_queue_analytics(self):

        with self.lock:

            self._calculate_average_service_time_unlocked()

            total_tokens = len(self.all_tokens)

            completed = sum(
                1 for token in self.all_tokens.values()
                if token["status"] == "Completed"
            )

            cancelled = sum(
                1 for token in self.all_tokens.values()
                if token["status"] == "Cancelled"
            )

            priority = sum(
                1 for token in self.all_tokens.values()
                if token["priority"]
            )

            regular = total_tokens - priority

            return {
                "total_tokens": total_tokens,
                "waiting_customers": (
                    len(self.priority_queue) +
                    len(self.normal_queue)
                ),
                "currently_serving": self.currently_serving,
                "completed_services": completed,
                "cancelled_tokens": cancelled,
                "priority_customers": priority,
                "regular_customers": regular,
                "average_service_time": round(
                    self.average_service_time, 2
                )
            }

    # Get analytics grouped by service type
    def get_service_analytics(self):

        with self.lock:

            service_stats = {}

            for token in self.all_tokens.values():

                service_name = token.get("service") or "Unknown"

                if service_name not in service_stats:

                    service_stats[service_name] = {
                        "service": service_name,
                        "total_customers": 0,
                        "waiting_customers": 0,
                        "currently_serving": 0,
                        "completed_services": 0,
                        "cancelled_tokens": 0,
                        "waiting_durations": [],
                        "service_durations": []
                    }

                stats = service_stats[service_name]

                stats["total_customers"] += 1

                status = token.get("status")

                if status == "Waiting":
                    stats["waiting_customers"] += 1

                elif status == "Serving":
                    stats["currently_serving"] += 1

                elif status == "Completed":
                    stats["completed_services"] += 1

                elif status == "Cancelled":
                    stats["cancelled_tokens"] += 1

                # Calculate time spent waiting before service starts
                created_at = token.get("created_at")
                started_at = token.get("started_at")

                if created_at and started_at:

                    try:
                        created = datetime.fromisoformat(created_at)
                        started = datetime.fromisoformat(started_at)

                        wait_duration = (
                            started - created
                        ).total_seconds() / 60

                        if wait_duration >= 0:
                            stats["waiting_durations"].append(
                                wait_duration
                            )

                    except (ValueError, TypeError):
                        pass

                # Calculate actual service duration
                completed_at = token.get("completed_at")

                if started_at and completed_at:

                    try:
                        started = datetime.fromisoformat(started_at)
                        completed = datetime.fromisoformat(completed_at)

                        service_duration = (
                            completed - started
                        ).total_seconds() / 60

                        if service_duration >= 0:
                            stats["service_durations"].append(
                                service_duration
                            )

                    except (ValueError, TypeError):
                        pass

            results = []

            for stats in service_stats.values():

                waiting_times = stats.pop("waiting_durations")
                service_times = stats.pop("service_durations")

                stats["average_wait_minutes"] = round(
                    sum(waiting_times) / len(waiting_times), 2
                ) if waiting_times else None

                stats["average_service_minutes"] = round(
                    sum(service_times) / len(service_times), 2
                ) if service_times else None

                results.append(stats)

            results.sort(
                key=lambda item: item["total_customers"],
                reverse=True
            )

            return results

    # Get hourly customer arrival analytics
    def get_peak_hour_analytics(self):

        with self.lock:

            # Create buckets for all 24 hours
            hourly_counts = {
                hour: 0 for hour in range(24)
            }

            # Count customers based on booking time
            for token in self.all_tokens.values():

                created_at = token.get("created_at")

                if not created_at:
                    continue

                try:
                    booking_time = datetime.fromisoformat(created_at)
                    hour = booking_time.hour

                    hourly_counts[hour] += 1

                except (ValueError, TypeError):
                    continue

            # Prepare hourly results
            hourly_data = []

            for hour in range(24):

                hourly_data.append({
                    "hour": hour,
                    "time": f"{hour:02d}:00 - {(hour + 1) % 24:02d}:00",
                    "customers": hourly_counts[hour]
                })

            # Identify the busiest hour
            busiest_hour = max(
                hourly_counts,
                key=hourly_counts.get
            )

            peak_customers = hourly_counts[busiest_hour]

            if peak_customers == 0:
                peak_hour_label = None
            else:
                peak_hour_label = (
                    f"{busiest_hour:02d}:00 - "
                    f"{(busiest_hour + 1) % 24:02d}:00"
                )

            # Calculate average arrivals per hour
            average_arrivals = round(
                sum(hourly_counts.values()) / 24, 2
            )

            return {
                "hourly_data": hourly_data,
                "busiest_hour": peak_hour_label,
                "peak_customers": peak_customers,
                "average_customers_per_hour": average_arrivals
            }
