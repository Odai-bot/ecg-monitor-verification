"""Small ECG monitoring algorithm: QRS detection, heart rate, alarms and signal quality."""
from .detector import detect_qrs
from .monitor import Alarm, AlarmLimits, MonitorResult, analyze

__all__ = ["Alarm", "AlarmLimits", "MonitorResult", "analyze", "detect_qrs"]
