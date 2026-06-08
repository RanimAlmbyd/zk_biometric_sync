import frappe
from frappe.utils import now_datetime


def sync_all_devices():
    devices = frappe.get_all(
        "Biometric Device",
        filters={"is_active": 1},
        fields=["name"]
    )

    if not devices:
        frappe.logger().info("ZK Biometric: No active devices found.")
        return

    for d in devices:
        try:
            sync_single_device(d.name)
        except Exception as e:
            frappe.log_error(
                title=f"ZK Biometric: error syncing {d.name}",
                message=str(e)
            )


def sync_single_device(device_name):
    from zk_biometric_sync.utils.zk_connector import pull_from_device
    from zk_biometric_sync.utils.erpnext_pusher import push_to_erpnext

    device = frappe.get_doc("Biometric Device", device_name)
    sync_time = now_datetime()

    pull = pull_from_device(device)

    if not pull["success"]:
        _save_log(device_name, sync_time, "Failed", 0, 0, pull["error"], pull["raw_log"])
        _update_device(device, sync_time, "Failed")
        return

    push = push_to_erpnext(pull["records"])

    status = "Success"
    error_msg = None

    if push["errors"]:
        error_msg = "\n".join([e["reason"] for e in push["errors"]])
        status = "Partial" if push["pushed"] > 0 else "Failed"

    _save_log(device_name, sync_time, status,
              len(pull["records"]), push["pushed"], error_msg, pull["raw_log"])
    _update_device(device, sync_time, status)


def _save_log(device, sync_time, status, fetched, pushed, error, raw_log):
    try:
        frappe.get_doc({
            "doctype": "Biometric Sync Log",
            "device": device,
            "sync_time": sync_time,
            "status": status,
            "records_fetched": fetched,
            "records_pushed": pushed,
            "error_message": error,
            "raw_log": raw_log,
        }).insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(title=f"ZK Biometric: could not save log", message=str(e))


def _update_device(device, sync_time, status):
    try:
        device.last_sync_time = sync_time
        device.last_sync_status = status
        device.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(title=f"ZK Biometric: could not update device status", message=str(e))


def cleanup_old_logs():
    from frappe.utils import add_days, today
    cutoff = add_days(today(), -90)
    old = frappe.get_all("Biometric Sync Log", filters={"sync_time": ("<", cutoff)}, fields=["name"])
    for log in old:
        frappe.delete_doc("Biometric Sync Log", log.name, ignore_permissions=True)
    if old:
        frappe.db.commit()