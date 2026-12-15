import json
from urllib.parse import parse_qs

from asgiref.sync import async_to_sync
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.layers import get_channel_layer

from . import oracle_db
from .auth_utils import decode_jwt


class LMSRealtimeConsumer(AsyncWebsocketConsumer):
    """
    Authenticated WebSocket channel for real-time LMS notifications,
    live peer-review feedback, revision reminders, and room broadcasts.
    """

    async def connect(self):
        qs = parse_qs(self.scope.get("query_string", b"").decode("utf-8"))
        token = (qs.get("token") or [""])[0]
        subprotocols = self.scope.get("subprotocols") or []
        chosen_subprotocol = None
        if not token:
            for sp in subprotocols:
                if sp.startswith("jwt."):
                    token = sp[4:]
                    chosen_subprotocol = sp
                    break
        if not token:
            await self.close(code=4001)
            return
        try:
            payload = decode_jwt(token)
            uid = int(payload["user_id"])
            user_row = oracle_db.query_one(
                "SELECT USER_ID, STUDENT_CODE, STATUS FROM LMS_USERS WHERE USER_ID = :usr_id",
                {"usr_id": uid},
            )
            if not user_row or user_row["status"] != "ACTIVE":
                await self.close(code=4003)
                return
            self.user_id = uid
            self.student_code = user_row.get("student_code", "")
            self.user_group = f"user_{self.user_id}"
            self.joined_rooms = set()
        except Exception:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.user_group, self.channel_name)
        await self.accept(subprotocol=chosen_subprotocol)
        await self.send(
            text_data=json.dumps(
                {"event": "connected", "user_id": self.user_id, "student_code": self.student_code}
            )
        )

    async def disconnect(self, close_code):
        if hasattr(self, "user_group"):
            await self.channel_layer.group_discard(self.user_group, self.channel_name)
        for room in getattr(self, "joined_rooms", set()):
            await self.channel_layer.group_discard(room, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return
        try:
            data = json.loads(text_data)
        except Exception:
            return

        action = data.get("action")
        room = str(data.get("room", "")).strip()
        if action == "join_room" and room and len(room) <= 48 and all(c.isalnum() or c == "_" for c in room):
            allowed = room == "announcements"
            if room.startswith("group_") and room[6:].isdigit():
                mem = oracle_db.query_one(
                    "SELECT MEMBER_ID FROM LMS_GROUP_MEMBERS WHERE GROUP_ID = :gid AND USER_ID = :usr_id",
                    {"gid": int(room[6:]), "usr_id": self.user_id},
                )
                allowed = bool(mem)
            if not allowed:
                await self.send(text_data=json.dumps({"event": "error", "message": "Room access denied."}))
                return
            grp = f"room_{room}"
            await self.channel_layer.group_add(grp, self.channel_name)
            self.joined_rooms.add(grp)
        elif action == "ping":
            await self.send(text_data=json.dumps({"event": "pong"}))

    async def lms_event(self, event):
        await self.send(text_data=json.dumps(event.get("payload", {})))


def push_notification(
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    link_url: str = "",
) -> int:
    """
    Persist a notification in Oracle LMS_NOTIFICATIONS and emit a live
    WebSocket event via Django Channels if a client is connected.
    """
    notif_id = oracle_db.execute_returning_id(
        """
        INSERT INTO LMS_NOTIFICATIONS (USER_ID, NOTIF_TYPE, TITLE, MESSAGE, LINK_URL, IS_READ)
        VALUES (:usr_id, :nt, :ttl, :msg, :lnk, 0)
        RETURNING NOTIF_ID INTO :out_id
        """,
        {
            "usr_id": user_id,
            "nt": notif_type[:30],
            "ttl": title[:180],
            "msg": message[:600],
            "lnk": link_url[:300],
        },
    )
    try:
        layer = get_channel_layer()
        if layer is not None:
            async_to_sync(layer.group_send)(
                f"user_{user_id}",
                {
                    "type": "lms_event",
                    "payload": {
                        "event": "notification",
                        "notif_id": notif_id,
                        "notif_type": notif_type,
                        "title": title,
                        "message": message,
                        "link_url": link_url,
                    },
                },
            )
    except Exception:
        pass
    return notif_id


def broadcast_room_event(room: str, payload: dict) -> None:
    try:
        layer = get_channel_layer()
        if layer is not None:
            async_to_sync(layer.group_send)(
                f"room_{room}",
                {"type": "lms_event", "payload": payload},
            )
    except Exception:
        pass
