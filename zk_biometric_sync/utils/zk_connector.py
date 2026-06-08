import frappe
from datetime import datetime


def pull_from_device(device) -> dict:
    try:
        from zk import ZK
    except ImportError:
        msg = "pyzk is not installed."
        frappe.log_error(title="ZK Biometric: missing pyzk", message=msg)
        return {"success": False, "records": [], "error": msg, "raw_log": ""}

    ip = device.ip_address
    port = int(device.port or 4370)
    clear_on_fetch = bool(device.clear_from_device_on_fetch)
    import_start = device.import_start_date

    log_lines = []
    records = []

    try:
        zk = ZK(ip, port=port, timeout=10, password=0, force_udp=False, ommit_ping=False)
        conn = zk.connect()
        log_lines.append(f"Connected to {ip}:{port}")

        conn.disable_device()
        attendances = conn.get_attendance()
        log_lines.append(f"Fetched {len(attendances)} records from device")

        for att in attendances:
            att_time = att.timestamp
            if isinstance(att_time, str):
                try:
                    att_time = datetime.strptime(att_time, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue

            if import_start:
                from frappe.utils import getdate
                if att_time.date() < getdate(import_start):
                    continue

            records.append({
                "user_id": str(att.user_id),
                "timestamp": att_time,
                "punch": att.punch,
            })

        log_lines.append(f"After filter: {len(records)} records")

        if clear_on_fetch:
            conn.clear_attendance()
            log_lines.append("Cleared records from device")

        conn.enable_device()
        conn.disconnect()

        return {
            "success": True,
            "records": records,
            "error": None,
            "raw_log": "\n".join(log_lines),
        }

    except Exception as e:
        log_lines.append(f"ERROR: {e}")
        frappe.log_error(title=f"ZK Biometric: device {ip} error", message=str(e))
        return {
            "success": False,
            "records": records,
            "error": str(e),
            "raw_log": "\n".join(log_lines),
        }