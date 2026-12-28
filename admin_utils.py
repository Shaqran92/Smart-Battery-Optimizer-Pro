import ctypes
import sys
import logging
from PyQt6.QtWidgets import QMessageBox

logger = logging.getLogger(__name__)

def is_admin():
    """Check if the script is running with administrator privileges."""
    if sys.platform != "win32":
        logger.warning("Admin check is only supported on Windows.")
        return False

    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception as e:
        logger.error(f"Failed to check admin status: {e}")
        return False

def request_admin_with_dialog(parent=None):
    """Request admin privileges with user-friendly dialog"""
    msg = QMessageBox(parent)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle("Administrator Privileges Required")
    msg.setText("This application requires administrator privileges to perform system optimizations.")
    msg.setInformativeText(
        "The following features require admin access:\n"
        "• Adjust screen brightness\n"
        "• Modify power settings\n"
        "• Terminate system processes\n"
        "• Clean temporary files\n"
        "• Modify startup items\n\n"
        "Would you like to restart with administrator privileges?"
    )
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    
    return msg.exec() == QMessageBox.StandardButton.Yes

def run_as_admin():
    """Restart the script with administrator privileges if not already running as admin."""
    if not is_admin():
        logger.info("Requesting admin privileges...")
        try:
            import os
            # Get the absolute path to the script
            script_path = os.path.abspath(sys.argv[0])
            # Quote the path in case it contains spaces
            args = f'"{script_path}"'
            if len(sys.argv) > 1:
                args += " " + " ".join(sys.argv[1:])
            
            result = ctypes.windll.shell32.ShellExecuteW(
                None, 
                "runas", 
                sys.executable, 
                args, 
                None, 
                1  # SW_SHOWNORMAL
            )
            # ShellExecuteW returns > 32 on success
            if result > 32:
                logger.info("Admin restart initiated successfully")
            else:
                logger.error(f"ShellExecuteW failed with code: {result}")
                return False
            sys.exit()
        except Exception as e:
            logger.error(f"Failed to restart as admin: {e}")
            return False
    return True

def check_admin_for_feature(feature_name="this feature", parent=None):
    """Check if admin is available for a specific feature"""
    if not is_admin():
        msg = QMessageBox(parent)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle("Administrator Required")
        msg.setText(f"{feature_name} requires administrator privileges.")
        msg.setInformativeText("Please restart the application as administrator to use this feature.")
        msg.exec()
        return False
    return True