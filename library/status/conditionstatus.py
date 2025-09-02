# # holds keys for alert condition migration related status
# # be sure to populate any values after removing commas if possible
# COND_NAME = 'ConditionName'
# SRC_MONITOR = 'SourceMonitor'
# TGT_MONITOR = 'TargetMonitor'
# TGT_ACCOUNT = 'TargetAccount'
# TGT_ENTITY = 'TargetEntity'
# COND_EXISTED_TARGET = 'ConditionExistedInTarget'
# SRC_ENTITY = 'SourceEntity'
# STATUS = 'status'
# ERROR = 'error'
# KEYS = [COND_NAME, SRC_MONITOR, TGT_ACCOUNT, TGT_MONITOR, SRC_ENTITY, TGT_ENTITY, COND_EXISTED_TARGET, STATUS, ERROR]
#
# from enum import Enum
#
# # holds keys for alert condition migration related status
# # be sure to populate any values after removing commas if possible
# class ConditionStatus(Enum):
#     COND_NAME = "ConditionName"
#     SRC_MONITOR = "SourceMonitor"
#     TGT_MONITOR = "TargetMonitor"
#     TGT_ACCOUNT = "TargetAccount"
#     TGT_ENTITY = "TargetEntity"
#     COND_EXISTED_TARGET = "ConditionExistedInTarget"
#     SRC_ENTITY = "SourceEntity"
#     STATUS = "status"
#     ERROR = "error"
#
# KEYS = [member.value for member in ConditionStatus]
# holds keys for alert condition migration related status
# be sure to populate any values after removing commas if possible
COND_NAME = "ConditionName"
SRC_MONITOR = "SourceMonitor"
TGT_MONITOR = "TargetMonitor"
TGT_ACCOUNT = "TargetAccount"
TGT_ENTITY = "TargetEntity"
COND_EXISTED_TARGET = "ConditionExistedInTarget"
SRC_ENTITY = "SourceEntity"
STATUS = "status"
ERROR = "error"
REUSED = "reused"

from enum import Enum

class ConditionStatus(Enum):
    COND_NAME = COND_NAME
    SRC_MONITOR = SRC_MONITOR
    TGT_MONITOR = TGT_MONITOR
    TGT_ACCOUNT = TGT_ACCOUNT
    TGT_ENTITY = TGT_ENTITY
    COND_EXISTED_TARGET = COND_EXISTED_TARGET
    SRC_ENTITY = SRC_ENTITY
    STATUS = STATUS
    ERROR = ERROR
    REUSED = REUSED
    # Add KEYS as a class attribute
# KEYS = [member.value for member in ConditionStatus]
    @classmethod
    def KEYS(cls):
        return [member.value for member in cls]
# Optional: Keep module-level KEYS for backward compatibility
#KEYS = ConditionStatus.KEYS