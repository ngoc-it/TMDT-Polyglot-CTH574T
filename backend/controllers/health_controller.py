from flask import Blueprint, jsonify
from backend.core.database import get_mysql_cursor, get_mongo_db

health_bp = Blueprint("health_bp", __name__, url_prefix="/api/health")

@health_bp.route("", methods=["GET"])
def check_health():
    status = {"mysql": "UNKNOWN", "mongodb": "UNKNOWN"}

    # Check MySQL Pool & Replication
    try:
        with get_mysql_cursor() as (cursor, conn):
            cursor.execute("SELECT @@hostname AS hostname, @@server_id AS server_id, VERSION() AS version;")
            row = cursor.fetchone()
            
            gr_role = "STANDALONE"
            try:
                cursor.execute("SELECT MEMBER_STATE, MEMBER_ROLE FROM performance_schema.replication_group_members WHERE MEMBER_ID = @@server_uuid;")
                gr_row = cursor.fetchone()
                if gr_row:
                    gr_role = f"GROUP_REPL ({gr_row['MEMBER_ROLE']}:{gr_row['MEMBER_STATE']})"
            except Exception:
                pass
                
            status["mysql"] = f"UP (ONLINE - {gr_role})"
            status["mysql_details"] = row
    except Exception as e:
        status["mysql"] = f"DEGRADED / DOWN: {str(e)}"

    # Check MongoDB Client & Replica Set
    try:
        db = get_mongo_db()
        ping_res = db.command("ping")

        rs_role = "STANDALONE"
        members_count = 1
        try:
            rs_res = db.client.admin.command("replSetGetStatus")
            members_count = len(rs_res.get("members", []))
            rs_role = f"REPL_SET ({rs_res.get('set', 'rs0')} - {members_count} node)"
        except Exception:
            pass

        status["mongodb"] = f"UP (ONLINE - {rs_role})"
        status["mongodb_details"] = {"ok": float(ping_res.get("ok", 1.0)), "members": members_count}
    except Exception as e:
        status["mongodb"] = f"DEGRADED / DOWN: {str(e)}"

    return jsonify({"success": True, "status": status}), 200
