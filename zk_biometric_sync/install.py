import subprocess
import sys
import frappe


def after_install():
    packages = ["pyzk>=0.9", "requests>=2.28.0", "pickledb"]
    
    for pkg in packages:
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg],
                check=True
            )
            frappe.logger().info(f"ZK Biometric: installed {pkg}")
        except subprocess.CalledProcessError as e:
            frappe.log_error(
                title=f"ZK Biometric: failed to install {pkg}",
                message=str(e)
            )