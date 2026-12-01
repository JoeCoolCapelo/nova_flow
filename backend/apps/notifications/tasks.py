from celery import shared_task

from apps.notifications.models import Notification
from apps.notifications.services import (
    deliver_notification_email,
    process_auto_closures,
    process_sla_reminders,
)


@shared_task(
    name="notifications.deliver_email",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def deliver_email_task(notification_id: str) -> None:
    notif = Notification.objects.select_related("recipient").filter(id=notification_id).first()
    if notif is not None:
        deliver_notification_email(notif)


@shared_task(name="notifications.process_sla_and_closures")
def process_sla_and_closures_task() -> dict[str, dict[str, int]]:
    closures = process_auto_closures()
    reminders = process_sla_reminders()
    return {"closures": closures, "reminders": reminders}
