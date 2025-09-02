# import logging
# import os
# from datetime import datetime
#
# class CentralLogger:
#     def __init__(self, log_dir='nr-account-migration/logs', log_file=None):
#         os.makedirs(log_dir, exist_ok=True)
#         if not log_file:
#             timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
#             log_file = f'migration_all_{timestamp}.log'
#         self.log_path = os.path.join(log_dir, log_file)
#         logging.basicConfig(
#             level=logging.DEBUG,
#             format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#             handlers=[
#                 logging.FileHandler(self.log_path),
#                 logging.StreamHandler()
#             ]
#         )
#     def get_logger(self, script_name):
#         return logging.getLogger(script_name)
#     def get_log_path(self):
#         return self.log_path