from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import oracle_db
from .auth_utils import IsAuthenticatedLMS
from .security_utils import sanitize_http_url, sanitize_plain_text


class SearchStudentsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        code = str(request.query_params.get("code", "")).strip()
        if not code:
            return Response({"students": []})

        rows = oracle_db.query(
            """
            SELECT u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                   u.TOTAL_XP, u.CURRENT_LEVEL,
                   p.AVATAR_URL, p.FRIEND_REQ_POL,
                   CASE WHEN p.SHOW_ONLINE = 1 THEN p.IS_ONLINE ELSE 0 END AS IS_ONLINE
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE u.USER_ID <> :usr_id
              AND u.STATUS = 'ACTIVE'
              AND (UPPER(u.STUDENT_CODE) LIKE UPPER(:q)
                OR LOWER(u.FIRST_NAME || ' ' || u.LAST_NAME) LIKE LOWER(:q))
            """,
            {"usr_id": uid, "q": f"%{code}%"},
        )
        return Response({"students": rows})


class FriendsOverviewView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        friends = oracle_db.query(
            """
            SELECT f.FRIENDSHIP_ID,
                   u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME,
                   u.TOTAL_XP, u.CURRENT_LEVEL, p.AVATAR_URL,
                   CASE WHEN p.SHOW_ONLINE = 1 THEN p.IS_ONLINE ELSE 0 END AS IS_ONLINE,
                   p.MSG_POLICY
            FROM LMS_FRIENDSHIPS f
            JOIN LMS_USERS u
              ON u.USER_ID = CASE WHEN f.REQUESTER_ID = :usr_id THEN f.ADDRESSEE_ID ELSE f.REQUESTER_ID END
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE f.STATUS = 'ACCEPTED'
              AND (f.REQUESTER_ID = :usr_id OR f.ADDRESSEE_ID = :usr_id)
            ORDER BY u.FIRST_NAME ASC
            """,
            {"usr_id": uid},
        )

        incoming = oracle_db.query(
            """
            SELECT f.FRIENDSHIP_ID, f.CREATED_AT,
                   u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.TOTAL_XP, p.AVATAR_URL
            FROM LMS_FRIENDSHIPS f
            JOIN LMS_USERS u ON u.USER_ID = f.REQUESTER_ID
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE f.ADDRESSEE_ID = :usr_id AND f.STATUS = 'PENDING'
            ORDER BY f.CREATED_AT DESC
            """,
            {"usr_id": uid},
        )

        outgoing = oracle_db.query(
            """
            SELECT f.FRIENDSHIP_ID, f.CREATED_AT,
                   u.USER_ID, u.STUDENT_CODE, u.FIRST_NAME, u.LAST_NAME, u.TOTAL_XP, p.AVATAR_URL
            FROM LMS_FRIENDSHIPS f
            JOIN LMS_USERS u ON u.USER_ID = f.ADDRESSEE_ID
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE f.REQUESTER_ID = :usr_id AND f.STATUS = 'PENDING'
            ORDER BY f.CREATED_AT DESC
            """,
            {"usr_id": uid},
        )
        return Response({"friends": friends, "incoming_requests": incoming, "outgoing_requests": outgoing})


class SendFriendRequestView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request):
        uid = request.user.user_id
        student_code = str(request.data.get("student_code", "")).strip()
        if not student_code:
            return Response({"error": "LMS Student ID is required."}, status=status.HTTP_400_BAD_REQUEST)

        target = oracle_db.query_one(
            """
            SELECT u.USER_ID, u.FIRST_NAME, p.FRIEND_REQ_POL
            FROM LMS_USERS u
            LEFT JOIN LMS_USER_PROFILES p ON p.USER_ID = u.USER_ID
            WHERE UPPER(u.STUDENT_CODE) = UPPER(:code) AND u.STATUS = 'ACTIVE'
            """,
            {"code": student_code},
        )
        if not target:
            return Response({"error": "No active student found with that LMS ID."}, status=status.HTTP_404_NOT_FOUND)
        target_id = int(target["user_id"])
        if target_id == uid:
            return Response({"error": "You cannot send a friend request to yourself."}, status=status.HTTP_400_BAD_REQUEST)
        if target.get("friend_req_pol") == "NOBODY":
            return Response({"error": "This student does not accept friend requests."}, status=status.HTTP_403_FORBIDDEN)

        existing = oracle_db.query_one(
            """
            SELECT FRIENDSHIP_ID, STATUS FROM LMS_FRIENDSHIPS
            WHERE (REQUESTER_ID = :a AND ADDRESSEE_ID = :b)
               OR (REQUESTER_ID = :b AND ADDRESSEE_ID = :a)
            """,
            {"a": uid, "b": target_id},
        )
        if existing:
            if existing["status"] == "ACCEPTED":
                return Response({"error": "You are already friends."}, status=status.HTTP_409_CONFLICT)
            if existing["status"] == "PENDING":
                return Response({"error": "A friend request is already pending."}, status=status.HTTP_409_CONFLICT)
            oracle_db.execute(
                "UPDATE LMS_FRIENDSHIPS SET REQUESTER_ID = :u, ADDRESSEE_ID = :t, STATUS = 'PENDING', UPDATED_AT = CURRENT_TIMESTAMP WHERE FRIENDSHIP_ID = :fid",
                {"u": uid, "t": target_id, "fid": existing["friendship_id"]},
            )
            return Response({"message": f"Friend request sent to {target['first_name']}."})

        oracle_db.execute(
            "INSERT INTO LMS_FRIENDSHIPS (REQUESTER_ID, ADDRESSEE_ID, STATUS) VALUES (:u, :t, 'PENDING')",
            {"u": uid, "t": target_id},
        )
        return Response({"message": f"Friend request sent to {target['first_name']}."}, status=status.HTTP_201_CREATED)


class RespondFriendRequestView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def post(self, request, friendship_id: int):
        uid = request.user.user_id
        action = str(request.data.get("action", "")).upper()
        if action not in ("ACCEPT", "REJECT"):
            return Response({"error": "Action must be ACCEPT or REJECT."}, status=status.HTTP_400_BAD_REQUEST)

        fr = oracle_db.query_one(
            "SELECT * FROM LMS_FRIENDSHIPS WHERE FRIENDSHIP_ID = :fid AND ADDRESSEE_ID = :usr_id AND STATUS = 'PENDING'",
            {"fid": friendship_id, "usr_id": uid},
        )
        if not fr:
            return Response({"error": "Pending friend request not found."}, status=status.HTTP_404_NOT_FOUND)

        new_status = "ACCEPTED" if action == "ACCEPT" else "REJECTED"
        oracle_db.execute(
            "UPDATE LMS_FRIENDSHIPS SET STATUS = :st, UPDATED_AT = CURRENT_TIMESTAMP WHERE FRIENDSHIP_ID = :fid",
            {"st": new_status, "fid": friendship_id},
        )
        return Response({"message": f"Friend request {new_status.lower()}."})

    def delete(self, request, friendship_id: int):
        uid = request.user.user_id
        deleted = oracle_db.execute(
            "DELETE FROM LMS_FRIENDSHIPS WHERE FRIENDSHIP_ID = :fid AND (REQUESTER_ID = :usr_id OR ADDRESSEE_ID = :usr_id)",
            {"fid": friendship_id, "usr_id": uid},
        )
        if not deleted:
            return Response({"error": "Friendship not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"message": "Friend removed."})


class DirectMessagesView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, peer_id: int):
        uid = request.user.user_id
        is_friend = oracle_db.query_one(
            """
            SELECT FRIENDSHIP_ID FROM LMS_FRIENDSHIPS
            WHERE STATUS = 'ACCEPTED'
              AND ((REQUESTER_ID = :u AND ADDRESSEE_ID = :p) OR (REQUESTER_ID = :p AND ADDRESSEE_ID = :u))
            """,
            {"u": uid, "p": peer_id},
        )
        if not is_friend:
            return Response({"error": "You can only message accepted friends."}, status=status.HTTP_403_FORBIDDEN)

        msgs = oracle_db.query(
            """
            SELECT m.MESSAGE_ID, m.SENDER_ID, m.RECIPIENT_ID, m.MESSAGE_TEXT, m.SHARED_URL,
                   m.IS_READ, m.CREATED_AT, u.FIRST_NAME AS SENDER_NAME
            FROM LMS_MESSAGES m
            JOIN LMS_USERS u ON u.USER_ID = m.SENDER_ID
            WHERE ((m.SENDER_ID = :u AND m.RECIPIENT_ID = :p)
                OR (m.SENDER_ID = :p AND m.RECIPIENT_ID = :u))
            ORDER BY m.CREATED_AT ASC
            """,
            {"u": uid, "p": peer_id},
        )
        oracle_db.execute(
            "UPDATE LMS_MESSAGES SET IS_READ = 1 WHERE SENDER_ID = :p AND RECIPIENT_ID = :u AND IS_READ = 0",
            {"p": peer_id, "u": uid},
        )
        return Response({"messages": msgs})

    def post(self, request, peer_id: int):
        uid = request.user.user_id
        text = sanitize_plain_text(request.data.get("message_text", ""), 2000)
        try:
            shared_url = sanitize_http_url(request.data.get("shared_url"), max_len=400)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not text:
            return Response({"error": "Message text is required."}, status=status.HTTP_400_BAD_REQUEST)

        is_friend = oracle_db.query_one(
            """
            SELECT FRIENDSHIP_ID FROM LMS_FRIENDSHIPS
            WHERE STATUS = 'ACCEPTED'
              AND ((REQUESTER_ID = :u AND ADDRESSEE_ID = :p) OR (REQUESTER_ID = :p AND ADDRESSEE_ID = :u))
            """,
            {"u": uid, "p": peer_id},
        )
        if not is_friend:
            return Response({"error": "Messaging is restricted to accepted friends."}, status=status.HTTP_403_FORBIDDEN)

        peer_prof = oracle_db.query_one(
            "SELECT MSG_POLICY FROM LMS_USER_PROFILES WHERE USER_ID = :p", {"p": peer_id}
        )
        if peer_prof and peer_prof.get("msg_policy") == "NOBODY":
            return Response({"error": "This student has disabled direct messages."}, status=status.HTTP_403_FORBIDDEN)

        oracle_db.execute(
            """
            INSERT INTO LMS_MESSAGES (SENDER_ID, RECIPIENT_ID, MESSAGE_TEXT, SHARED_URL)
            VALUES (:u, :p, :txt, :url)
            """,
            {"u": uid, "p": peer_id, "txt": text, "url": shared_url},
        )
        return Response({"message": "Message sent."}, status=status.HTTP_201_CREATED)


class GroupsView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request):
        uid = request.user.user_id
        groups = oracle_db.query(
            """
            SELECT g.GROUP_ID, g.NAME, g.DESCRIPTION, g.COURSE_ID, c.TITLE AS COURSE_TITLE,
                   (SELECT COUNT(*) FROM LMS_GROUP_MEMBERS gm WHERE gm.GROUP_ID = g.GROUP_ID) AS MEMBER_COUNT,
                   (SELECT COUNT(*) FROM LMS_GROUP_MEMBERS gm WHERE gm.GROUP_ID = g.GROUP_ID AND gm.USER_ID = :usr_id) AS IS_MEMBER
            FROM LMS_GROUPS g
            LEFT JOIN LMS_COURSES c ON c.COURSE_ID = g.COURSE_ID
            ORDER BY g.CREATED_AT DESC
            """,
            {"usr_id": uid},
        )
        return Response({"groups": groups})

    def post(self, request):
        uid = request.user.user_id
        name = str(request.data.get("name", "")).strip()
        desc = str(request.data.get("description", "")).strip()
        course_id = request.data.get("course_id") or None
        if not name:
            return Response({"error": "Group name is required."}, status=status.HTTP_400_BAD_REQUEST)

        gid = oracle_db.execute_returning_id(
            """
            INSERT INTO LMS_GROUPS (NAME, DESCRIPTION, COURSE_ID, CREATED_BY)
            VALUES (:name, :descr, :cid, :usr_id)
            RETURNING GROUP_ID INTO :out_id
            """,
            {"name": name, "descr": desc, "cid": course_id, "usr_id": uid},
        )
        oracle_db.execute(
            "INSERT INTO LMS_GROUP_MEMBERS (GROUP_ID, USER_ID) VALUES (:gid, :usr_id)",
            {"gid": gid, "usr_id": uid},
        )
        return Response({"group_id": gid, "message": "Study group created!"}, status=status.HTTP_201_CREATED)


class GroupMessagesView(APIView):
    permission_classes = [IsAuthenticatedLMS]

    def get(self, request, group_id: int):
        uid = request.user.user_id
        # Auto-join public study group on view if not yet a member
        is_mem = oracle_db.query_one(
            "SELECT MEMBER_ID FROM LMS_GROUP_MEMBERS WHERE GROUP_ID = :gid AND USER_ID = :usr_id",
            {"gid": group_id, "usr_id": uid},
        )
        if not is_mem:
            oracle_db.execute(
                "INSERT INTO LMS_GROUP_MEMBERS (GROUP_ID, USER_ID) VALUES (:gid, :usr_id)",
                {"gid": group_id, "usr_id": uid},
            )

        msgs = oracle_db.query(
            """
            SELECT m.MESSAGE_ID, m.SENDER_ID, m.MESSAGE_TEXT, m.SHARED_URL, m.CREATED_AT,
                   u.FIRST_NAME, u.LAST_NAME, u.STUDENT_CODE
            FROM LMS_MESSAGES m
            JOIN LMS_USERS u ON u.USER_ID = m.SENDER_ID
            WHERE m.GROUP_ID = :gid
            ORDER BY m.CREATED_AT ASC
            """,
            {"gid": group_id},
        )
        return Response({"messages": msgs})

    def post(self, request, group_id: int):
        uid = request.user.user_id
        grp = oracle_db.query_one("SELECT GROUP_ID FROM LMS_GROUPS WHERE GROUP_ID = :gid", {"gid": group_id})
        if not grp:
            return Response({"error": "Study group not found."}, status=status.HTTP_404_NOT_FOUND)
        text = sanitize_plain_text(request.data.get("message_text", ""), 2000)
        try:
            shared_url = sanitize_http_url(request.data.get("shared_url"), max_len=400)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not text:
            return Response({"error": "Message text is required."}, status=status.HTTP_400_BAD_REQUEST)

        oracle_db.execute(
            """
            INSERT INTO LMS_MESSAGES (SENDER_ID, GROUP_ID, MESSAGE_TEXT, SHARED_URL)
            VALUES (:usr_id, :gid, :txt, :url)
            """,
            {"usr_id": uid, "gid": group_id, "txt": text, "url": shared_url},
        )
        return Response({"message": "Posted to group."}, status=status.HTTP_201_CREATED)
