import frappe

PUNCH_MAP = {
    0: "IN",
    1: "OUT",
    4: "IN",
    5: "OUT",
}


def push_to_erpnext(records: list) -> dict:
    pushed = 0
    skipped = 0
    errors = []

    for rec in records:
        user_id = rec["user_id"]
        timestamp = rec["timestamp"]
        log_type = PUNCH_MAP.get(int(rec.get("punch", 0)), "IN")

        # ابحث عن الموظف عبر Attendance Device ID
        employee = frappe.db.get_value(
            "Employee",
            {"attendance_device_id": user_id, "status": "Active"},
            ["name", "employee_name"],
            as_dict=True,
        )

        if not employee:
            skipped += 1
            errors.append({
                "record": str(rec),
                "reason": f"No active employee found with Device ID = {user_id}",
            })
            continue

        # تحقق من التكرار
        exists = frappe.db.exists("Employee Checkin", {
            "employee": employee.name,
            "time": timestamp,
            "log_type": log_type,
        })

        if exists:
            skipped += 1
            continue

        try:
            frappe.get_doc({
                "doctype": "Employee Checkin",
                "employee": employee.name,
                "log_type": log_type,
                "time": timestamp,
                "device_id": user_id,
            }).insert(ignore_permissions=True)
            frappe.db.commit()
            pushed += 1

        except Exception as e:
            skipped += 1
            errors.append({
                "record": str(rec),
                "reason": str(e),
            })
            frappe.log_error(
                title=f"ZK Biometric: checkin failed for {employee.name}",
                message=str(e)
            )

    return {"pushed": pushed, "skipped": skipped, "errors": errors}