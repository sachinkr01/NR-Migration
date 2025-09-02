# import argparse
# import copy
# import json
# import os
# from datetime import datetime
#
# import library.clients.alertsclient as ac
# import library.clients.entityclient as ec
# import library.clients.monitorsclient as mc
# import library.localstore as ls
# import library.migrationlogger as m_logger
# import library.migrator.app_conditions as app_conditions
# import library.migrator.extsvc_conditions as ext_conditions
# import library.migrator.infra_conditions as infra_conditions
# import library.migrator.loc_failure_conditions as loc_conditions
# import library.migrator.nrql_conditions as nrql_conditions
# import library.utils as utils
#
# logger = m_logger.get_logger(os.path.basename(__file__))
#
# ALL_CONDITIONS = ['app_conditions', 'nrql_conditions', 'ext_svc_conditions', 'infra_conditions',
#                   'loc_failure_conditions']
#
#
# # Removed 'synthetics_conditions' from ALL_CONDITIONS to skip synthetics
#
# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id,
#                        tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     for policy in policies:
#         policy_name = policy['name']
#         src_policy = ls.load_json_policy(src_acct_id, policy_name)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#
#         # Initialize condition migrators (excluding synthetics)
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExternalServiceConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_api_key, src_region, src_policy,
#                                          tgt_api_key, tgt_acct_id, tgt_region, entity_file, match_source_state)
#
#     policy_cond_file = f'{src_acct_id}_{policy_name_file}_{tgt_acct_id}_conditions.csv'
#     ls.write_conditions_csv(all_alert_status, policy_cond_file)
#     logger.info('Created %s', policy_cond_file)
#
#
# def main():
#     parser = argparse.ArgumentParser(description='Migrate conditions between accounts')
#     parser.add_argument('--sourceAccount', nargs=1, type=str, required=True, help='Source account ID')
#     parser.add_argument('--sourceApiKey', nargs=1, type=str, help='Source API key or set ENV_SOURCE_API_KEY')
#     parser.add_argument('--sourceRegion', nargs=1, type=str, default=['us'], help='Source region (us or eu)')
#     parser.add_argument('--targetAccount', nargs=1, type=str, required=True, help='Target account ID')
#     parser.add_argument('--targetApiKey', nargs=1, type=str, help='Target API key or set ENV_TARGET_API_KEY')
#     parser.add_argument('--targetRegion', nargs=1, type=str, default=['us'], help='Target region (us or eu)')
#     parser.add_argument('--fromFile', nargs=1, type=str, required=True, help='CSV file with list of policies')
#     parser.add_argument('--app_conditions', action='store_true', help='Migrate APM app conditions')
#     parser.add_argument('--nrql_conditions', action='store_true', help='Migrate NRQL conditions')
#     parser.add_argument('--ext_svc_conditions', action='store_true', help='Migrate external service conditions')
#     parser.add_argument('--infra_conditions', action='store_true', help='Migrate infrastructure conditions')
#     parser.add_argument('--loc_failure_conditions', action='store_true', help='Migrate location failure conditions')
#     parser.add_argument('--all', action='store_true', help='Migrate all condition types (except synthetics)')
#     parser.add_argument('--useLocal', action='store_true', help='Use local JSON instead of API')
#     parser.add_argument('--matchSourceState', action='store_true', help='Match source condition enabled/disabled state')
#     parser.add_argument('--synthetics', action='store_true', help='Migrate synthetic conditions')
#
#     args = parser.parse_args()
#
#     src_api_key = utils.ensure_source_api_key(args)
#     if not src_api_key:
#         utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
#     tgt_api_key = utils.ensure_target_api_key(args)
#     if not tgt_api_key:
#         utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')
#
#     condition_types = []
#     if args.all:
#         condition_types = ALL_CONDITIONS
#     else:
#         if args.app_conditions:
#             condition_types.append('app_conditions')
#         if args.nrql_conditions:
#             condition_types.append('nrql_conditions')
#         if args.ext_svc_conditions:
#             condition_types.append('ext_svc_conditions')
#         if args.infra_conditions:
#             condition_types.append('infra_conditions')
#         if args.loc_failure_conditions:
#             condition_types.append('loc_failure_conditions')
#
#     if not condition_types:
#         logger.error('No condition types specified. Use --all or specify individual types.')
#         exit(1)
#
#     migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
#                        args.targetAccount[0], args.targetRegion[0], src_api_key,
#                        args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
#                        condition_types, args.useLocal, args.matchSourceState)
#
#
# if __name__ == '__main__':
#     main()
# import argparse
# import copy
# import json
# import os
# import requests
# from datetime import datetime
# import library.clients.alertsclient as ac
# import library.clients.entityclient as ec
# import library.clients.monitorsclient as mc
# import library.localstore as ls
# import library.migrationlogger as m_logger
# import library.migrator.app_conditions as app_conditions
# import library.migrator.extsvc_conditions as ext_conditions
# import library.migrator.infra_conditions as infra_conditions
# import library.migrator.loc_failure_conditions as loc_conditions
# import library.migrator.nrql_conditions as nrql_conditions
# import library.migrator.synth_conditions as synth_conditions
# import library.utils as utils
#
# logger = m_logger.get_logger(os.path.basename(__file__))
#
# ALL_CONDITIONS = ['app_conditions', 'nrql_conditions', 'ext_svc_conditions', 'infra_conditions',
#                   'loc_failure_conditions', 'synth_conditions']
#
#
# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id,
#                        tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     for policy in policies:
#         policy_name = policy['name']
#         # Use load_alert_policies instead of load_json_policy
#         src_policies = ls.load_alert_policies(src_acct_id)
#         src_policy = next((p for p in src_policies.get('policies', []) if p.get('name') == policy_name), None)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             logger.error('Policy %s not found in source account %s', policy_name, src_acct_id)
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#
#         # Direct API call to fetch target policies
#         url = f"https://api.newrelic.com/v2/alerts_policies.json"
#         headers = {"Api-Key": tgt_api_key, "Content-Type": "application/json"}
#         params = {"account_id": tgt_acct_id}
#         try:
#             response = requests.get(url, headers=headers, params=params)
#             response.raise_for_status()
#             tgt_policies = response.json().get('policies', [])
#             tgt_policy = next((p for p in tgt_policies if p.get('name') == policy_name), None)
#         except requests.exceptions.RequestException as e:
#             logger.error('Failed to fetch target policies for account %s: %s', tgt_acct_id, str(e))
#             all_alert_status[policy_name] = {'error': f'Failed to fetch target policies: {str(e)}'}
#             continue
#         if not tgt_policy:
#             logger.error('Target policy %s not found', policy_name)
#             all_alert_status[policy_name] = {'error': 'Target policy not found'}
#             continue
#
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),  # Corrected class name
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_api_key, src_region, src_policy,
#                                          tgt_acct_id, tgt_api_key, tgt_region, tgt_policy, match_source_state)
#
#     policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
#     ls.save_status_csv(policy_cond_file, all_alert_status, ac.ConditionStatus)
#     logger.info('Created %s', policy_cond_file)
#
#
# def main():
#     parser = argparse.ArgumentParser(description='Migrate conditions between accounts')
#     parser.add_argument('--sourceAccount', nargs=1, type=str, required=True, help='Source account ID')
#     parser.add_argument('--sourceApiKey', nargs=1, type=str, help='Source API key or set ENV_SOURCE_API_KEY')
#     parser.add_argument('--sourceRegion', nargs=1, type=str, default=['us'], help='Source region (us or eu)')
#     parser.add_argument('--targetAccount', nargs=1, type=str, required=True, help='Target account ID')
#     parser.add_argument('--targetApiKey', nargs=1, type=str, help='Target API key or set ENV_TARGET_API_KEY')
#     parser.add_argument('--targetRegion', nargs=1, type=str, default=['us'], help='Target region (us or eu)')
#     parser.add_argument('--fromFile', nargs=1, type=str, required=True, help='CSV file with list of policies')
#     parser.add_argument('--app_conditions', action='store_true', help='Migrate APM app conditions')
#     parser.add_argument('--nrql_conditions', action='store_true', help='Migrate NRQL conditions')
#     parser.add_argument('--ext_svc_conditions', action='store_true', help='Migrate external service conditions')
#     parser.add_argument('--infra_conditions', action='store_true', help='Migrate infrastructure conditions')
#     parser.add_argument('--loc_failure_conditions', action='store_true', help='Migrate location failure conditions')
#     parser.add_argument('--all', action='store_true', help='Migrate all condition types')
#     parser.add_argument('--useLocal', action='store_true', help='Use local JSON instead of API')
#     parser.add_argument('--synthetics', action='store_true', help='Migrate synthetic conditions')
#     parser.add_argument('--matchSourceState', action='store_true', help='Match source condition enabled/disabled state')
#
#     args = parser.parse_args()
#
#     src_api_key = utils.ensure_source_api_key(args)
#     if not src_api_key:
#         utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
#     tgt_api_key = utils.ensure_target_api_key(args)
#     if not tgt_api_key:
#         utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')
#
#     condition_types = []
#     if args.all:
#         condition_types = ALL_CONDITIONS
#     else:
#         if args.app_conditions:
#             condition_types.append('app_conditions')
#         if args.nrql_conditions:
#             condition_types.append('nrql_conditions')
#         if args.ext_svc_conditions:
#             condition_types.append('ext_svc_conditions')
#         if args.infra_conditions:
#             condition_types.append('infra_conditions')
#         if args.loc_failure_conditions:
#             condition_types.append('loc_failure_conditions')
#
#     if not condition_types:
#         logger.error('No condition types specified. Use --all or specify individual types.')
#         exit(1)
#
#     migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
#                        args.targetAccount[0], args.targetRegion[0] if args.targetRegion else args.sourceRegion[0],
#                        src_api_key, args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
#                        condition_types, args.useLocal, args.matchSourceState)
#
#
# if __name__ == '__main__':
#     main()
#
# if __name__ == '__main__':
#     main()


# import argparse
# import copy
# import json
# import os
# import requests
# from datetime import datetime
# import library.clients.alertsclient as ac
# import library.clients.entityclient as ec
# import library.clients.monitorsclient as mc
# import library.localstore as ls
# import library.migrationlogger as m_logger
# import library.migrator.app_conditions as app_conditions
# import library.migrator.extsvc_conditions as ext_conditions
# import library.migrator.infra_conditions as infra_conditions
# import library.migrator.loc_failure_conditions as loc_conditions
# import library.migrator.nrql_conditions as nrql_conditions
# import library.migrator.synth_conditions as synth_conditions
# import library.utils as utils
#
# logger = m_logger.get_logger(os.path.basename(__file__))
#
# ALL_CONDITIONS = ['app_conditions', 'nrql_conditions', 'ext_svc_conditions', 'infra_conditions',
#                   'loc_failure_conditions', 'synth_conditions']
#
#
# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id,
#                        tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     for policy in policies:
#         policy_name = policy['name']
#         # Use load_alert_policies instead of load_json_policy
#         src_policies = ls.load_alert_policies(src_acct_id)
#         src_policy = next((p for p in src_policies.get('policies', []) if p.get('name') == policy_name), None)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             logger.error('Policy %s not found in source account %s', policy_name, src_acct_id)
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#
#         # Direct API call to fetch target policies
#         url = f"https://api.newrelic.com/v2/alerts_policies.json"
#         headers = {"Api-Key": tgt_api_key, "Content-Type": "application/json"}
#         params = {"account_id": tgt_acct_id}
#         try:
#             response = requests.get(url, headers=headers, params=params)
#             response.raise_for_status()
#             tgt_policies = response.json().get('policies', [])
#             tgt_policy = next((p for p in tgt_policies if p.get('name') == policy_name), None)
#         except requests.exceptions.RequestException as e:
#             logger.error('Failed to fetch target policies for account %s: %s', tgt_acct_id, str(e))
#             all_alert_status[policy_name] = {'error': f'Failed to fetch target policies: {str(e)}'}
#             continue
#         if not tgt_policy:
#             logger.error('Target policy %s not found', policy_name)
#             all_alert_status[policy_name] = {'error': 'Target policy not found'}
#             continue
#
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region,
#                                          src_policy,
#                                          tgt_acct_id, tgt_api_key, tgt_region, tgt_policy, match_source_state)
#
#     policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
#     ls.save_status_csv(policy_cond_file, all_alert_status, ac.ConditionStatus)
#     logger.info('Created %s', policy_cond_file)
#
#
# def main():
#     parser = argparse.ArgumentParser(description='Migrate conditions between accounts')
#     parser.add_argument('--sourceAccount', nargs=1, type=str, required=True, help='Source account ID')
#     parser.add_argument('--sourceApiKey', nargs=1, type=str, help='Source API key or set ENV_SOURCE_API_KEY')
#     parser.add_argument('--sourceRegion', nargs=1, type=str, default=['us'], help='Source region (us or eu)')
#     parser.add_argument('--targetAccount', nargs=1, type=str, required=True, help='Target account ID')
#     parser.add_argument('--targetApiKey', nargs=1, type=str, help='Target API key or set ENV_TARGET_API_KEY')
#     parser.add_argument('--targetRegion', nargs=1, type=str, default=['us'], help='Target region (us or eu)')
#     parser.add_argument('--fromFile', nargs=1, type=str, required=True, help='CSV file with list of policies')
#     parser.add_argument('--app_conditions', action='store_true', help='Migrate APM app conditions')
#     parser.add_argument('--nrql_conditions', action='store_true', help='Migrate NRQL conditions')
#     parser.add_argument('--ext_svc_conditions', action='store_true', help='Migrate external service conditions')
#     parser.add_argument('--infra_conditions', action='store_true', help='Migrate infrastructure conditions')
#     parser.add_argument('--loc_failure_conditions', action='store_true', help='Migrate location failure conditions')
#     parser.add_argument('--all', action='store_true', help='Migrate all condition types')
#     parser.add_argument('--useLocal', action='store_true', help='Use local JSON instead of API')
#     parser.add_argument('--matchSourceState', action='store_true', help='Match source condition enabled/disabled state')
#
#     args = parser.parse_args()
#
#     src_api_key = utils.ensure_source_api_key(args)
#     if not src_api_key:
#         utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
#     tgt_api_key = utils.ensure_target_api_key(args)
#     if not tgt_api_key:
#         utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')
#
#     condition_types = []
#     if args.all:
#         condition_types = ALL_CONDITIONS
#     else:
#         if args.app_conditions:
#             condition_types.append('app_conditions')
#         if args.nrql_conditions:
#             condition_types.append('nrql_conditions')
#         if args.ext_svc_conditions:
#             condition_types.append('ext_svc_conditions')
#         if args.infra_conditions:
#             condition_types.append('infra_conditions')
#         if args.loc_failure_conditions:
#             condition_types.append('loc_failure_conditions')
#
#     if not condition_types:
#         logger.error('No condition types specified. Use --all or specify individual types.')
#         exit(1)
#
#     migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
#                        args.targetAccount[0], args.targetRegion[0] if args.targetRegion else args.sourceRegion[0],
#                        src_api_key, args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
#                        condition_types, args.useLocal, args.matchSourceState)
#
#
# if __name__ == '__main__':
#     main()


# import argparse
# import copy
# import json
# import os
# import requests
# from datetime import datetime
# import library.clients.alertsclient as ac
# import library.clients.entityclient as ec
# import library.clients.monitorsclient as mc
# import library.localstore as ls
# import library.migrationlogger as m_logger
# import library.migrator.app_conditions as app_conditions
# import library.migrator.extsvc_conditions as ext_conditions
# import library.migrator.infra_conditions as infra_conditions
# import library.migrator.loc_failure_conditions as loc_conditions
# import library.migrator.nrql_conditions as nrql_conditions
# import library.migrator.synth_conditions as synth_conditions
# import library.utils as utils
# import library.status.conditionstatus as cs  # Added import for ConditionStatus
#
# logger = m_logger.get_logger(os.path.basename(__file__))
#
# ALL_CONDITIONS = ['app_conditions', 'nrql_conditions', 'ext_svc_conditions', 'infra_conditions',
#                   'loc_failure_conditions', 'synth_conditions']
#
#
# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id,
#                        tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     for policy in policies:
#         policy_name = policy['name']
#         # Use load_alert_policies instead of load_json_policy
#         src_policies = ls.load_alert_policies(src_acct_id)
#         src_policy = next((p for p in src_policies.get('policies', []) if p.get('name') == policy_name), None)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             logger.error('Policy %s not found in source account %s', policy_name, src_acct_id)
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#
#         # Direct API call to fetch target policies
#         url = f"https://api.newrelic.com/v2/alerts_policies.json"
#         headers = {"Api-Key": tgt_api_key, "Content-Type": "application/json"}
#         params = {"account_id": tgt_acct_id}
#         try:
#             response = requests.get(url, headers=headers, params=params)
#             response.raise_for_status()
#             tgt_policies = response.json().get('policies', [])
#             tgt_policy = next((p for p in tgt_policies if p.get('name') == policy_name), None)
#         except requests.exceptions.RequestException as e:
#             logger.error('Failed to fetch target policies for account %s: %s', tgt_acct_id, str(e))
#             all_alert_status[policy_name] = {'error': f'Failed to fetch target policies: {str(e)}'}
#             continue
#         if not tgt_policy:
#             logger.error('Target policy %s not found', policy_name)
#             all_alert_status[policy_name] = {'error': 'Target policy not found'}
#             continue
#
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region,
#                                          src_policy,
#                                          tgt_acct_id, tgt_api_key, tgt_region, tgt_policy, match_source_state)
#
#     policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
#     ls.save_status_csv(policy_cond_file, all_alert_status, cs.ConditionStatus)  # Updated to cs.ConditionStatus
#     logger.info('Created %s', policy_cond_file)
#
#
# def main():
#     parser = argparse.ArgumentParser(description='Migrate conditions between accounts')
#     parser.add_argument('--sourceAccount', nargs=1, type=str, required=True, help='Source account ID')
#     parser.add_argument('--sourceApiKey', nargs=1, type=str, help='Source API key or set ENV_SOURCE_API_KEY')
#     parser.add_argument('--sourceRegion', nargs=1, type=str, default=['us'], help='Source region (us or eu)')
#     parser.add_argument('--targetAccount', nargs=1, type=str, required=True, help='Target account ID')
#     parser.add_argument('--targetApiKey', nargs=1, type=str, help='Target API key or set ENV_TARGET_API_KEY')
#     parser.add_argument('--targetRegion', nargs=1, type=str, default=['us'], help='Target region (us or eu)')
#     parser.add_argument('--fromFile', nargs=1, type=str, required=True, help='CSV file with list of policies')
#     parser.add_argument('--app_conditions', action='store_true', help='Migrate APM app conditions')
#     parser.add_argument('--nrql_conditions', action='store_true', help='Migrate NRQL conditions')
#     parser.add_argument('--ext_svc_conditions', action='store_true', help='Migrate external service conditions')
#     parser.add_argument('--infra_conditions', action='store_true', help='Migrate infrastructure conditions')
#     parser.add_argument('--loc_failure_conditions', action='store_true', help='Migrate location failure conditions')
#     parser.add_argument('--all', action='store_true', help='Migrate all condition types')
#     parser.add_argument('--useLocal', action='store_true', help='Use local JSON instead of API')
#     parser.add_argument('--matchSourceState', action='store_true', help='Match source condition enabled/disabled state')
#
#     args = parser.parse_args()
#
#     src_api_key = utils.ensure_source_api_key(args)
#     if not src_api_key:
#         utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
#     tgt_api_key = utils.ensure_target_api_key(args)
#     if not tgt_api_key:
#         utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')
#
#     condition_types = []
#     if args.all:
#         condition_types = ALL_CONDITIONS
#     else:
#         if args.app_conditions:
#             condition_types.append('app_conditions')
#         if args.nrql_conditions:
#             condition_types.append('nrql_conditions')
#         if args.ext_svc_conditions:
#             condition_types.append('ext_svc_conditions')
#         if args.infra_conditions:
#             condition_types.append('infra_conditions')
#         if args.loc_failure_conditions:
#             condition_types.append('loc_failure_conditions')
#
#     if not condition_types:
#         logger.error('No condition types specified. Use --all or specify individual types.')
#         exit(1)
#
#     migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
#                        args.targetAccount[0], args.targetRegion[0] if args.targetRegion else args.sourceRegion[0],
#                        src_api_key, args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
#                        condition_types, args.useLocal, args.matchSourceState)
#
#
# if __name__ == '__main__':
#     main()
import argparse
import copy
import json
import os
import requests
from datetime import datetime
import library.clients.alertsclient as ac
import library.clients.entityclient as ec
import library.clients.monitorsclient as mc
import library.localstore as ls
import library.migrationlogger as m_logger
import library.migrator.app_conditions as app_conditions
import library.migrator.extsvc_conditions as ext_conditions
import library.migrator.infra_conditions as infra_conditions
import library.migrator.loc_failure_conditions as loc_conditions
import library.migrator.nrql_conditions as nrql_conditions
import library.migrator.synth_conditions as synth_conditions
import library.utils as utils
import library.status.conditionstatus as cs

logger = m_logger.get_logger(os.path.basename(__file__))

ALL_CONDITIONS = ['app_conditions', 'nrql_conditions', 'ext_svc_conditions', 'infra_conditions',
                  'loc_failure_conditions', 'synth_conditions']


# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id,
#                        tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     for policy in policies:
#         policy_name = policy['name']
#         # Use load_alert_policies instead of load_json_policy
#         src_policies = ls.load_alert_policies(src_acct_id)
#         src_policy = next((p for p in src_policies.get('policies', []) if p.get('name') == policy_name), None)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             logger.error('Policy %s not found in source account %s', policy_name, src_acct_id)
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#
#         # Direct API call to fetch target policies
#         url = f"https://api.newrelic.com/v2/alerts_policies.json"
#         headers = {"Api-Key": tgt_api_key, "Content-Type": "application/json"}
#         params = {"account_id": tgt_acct_id}
#         try:
#             response = requests.get(url, headers=headers, params=params)
#             response.raise_for_status()
#             tgt_policies = response.json().get('policies', [])
#             tgt_policy = next((p for p in tgt_policies if p.get('name') == policy_name), None)
#         except requests.exceptions.RequestException as e:
#             logger.error('Failed to fetch target policies for account %s: %s', tgt_acct_id, str(e))
#             all_alert_status[policy_name] = {'error': f'Failed to fetch target policies: {str(e)}'}
#             continue
#         if not tgt_policy:
#             logger.error('Target policy %s not found', policy_name)
#             all_alert_status[policy_name] = {'error': 'Target policy not found'}
#             continue
#
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region,
#                                          src_policy,
#                                          tgt_acct_id, tgt_api_key, tgt_region, tgt_policy, match_source_state)
#
#     # Ensure the output file is saved in the same directory as the input file or a default directory
#     output_dir = os.path.dirname(policy_name_file) or 'output'
#     policy_cond_file = os.path.join(output_dir,
#                                     f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv')
#     ls.save_status_csv(policy_cond_file, all_alert_status, cs.ConditionStatus)
#     logger.info('Created %s', policy_cond_file)
#


# [Existing imports and constants remain unchanged]

# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id, tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state, reuse_existing=False):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     tgt_policies = ac.get_all_alert_policies(tgt_api_key, tgt_region)['policies']
#     tgt_conditions_by_name = {}
#     for policy in tgt_policies:
#         conditions = ac.get_conditions(tgt_api_key, policy['id'], tgt_region)
#         for cond in conditions.get('conditions', []):
#             tgt_conditions_by_name[(policy['name'], cond['name'])] = cond
#
#     for policy in policies:
#         policy_name = policy['name']
#         src_policy = ls.load_json_policy(src_acct_id, policy_name)
#         if not src_policy:
#             all_alert_status[policy_name] = {'error': 'Policy not found in source account'}
#             continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExternalServiceConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator()
#         }
#
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_api_key, src_region, src_policy,
#                                          tgt_api_key, tgt_acct_id, tgt_region, entity_file, match_source_state, reuse_existing, tgt_conditions_by_name)
#
#     policy_cond_file = f'{src_acct_id}_{policy_name_file}_{tgt_acct_id}_conditions.csv'
#     ls.write_conditions_csv(all_alert_status, policy_cond_file)
#     logger.info('Created %s', policy_cond_file)



# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id, tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state, reuse_existing=False):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     tgt_policies = ac.get_all_alert_policies(tgt_api_key, tgt_region)['policies']
#     tgt_policies_by_name = {p['name']: p for p in tgt_policies}
#     tgt_conditions = {}  # Fetch all conditions from target
#     for policy in tgt_policies:
#         conditions = ac.get_all_conditions(tgt_api_key, policy['id'], tgt_region)
#         for cond in conditions:
#             tgt_conditions[(policy['name'], cond['name'])] = cond
#
#     for policy in policies:
#         policy_name = policy['name']
#         if reuse_existing and policy_name in tgt_policies_by_name:
#             logger.info(f"Policy '{policy_name}' exists, reusing it.")
#             tgt_policy_id = tgt_policies_by_name[policy_name]['id']
#         else:
#             result = ac.create_policy(tgt_api_key, policy_name, tgt_region)
#             if 'policy' in result:
#                 tgt_policy_id = result['policy']['id']
#             else:
#                 logger.error(f"Failed to create policy '{policy_name}'.")
#                 continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExternalServiceConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator(),  # Add this
#         }
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region, tgt_acct_id, tgt_api_key, tgt_region, tgt_policy_id, match_source_state, reuse_existing, tgt_conditions)
#     policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
#     ls.save_status_csv(policy_cond_file, all_alert_status, cs.ConditionStatus)
#     logger.info('Created %s', policy_cond_file)
# def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id, tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state, reuse_existing=False):
#     all_alert_status = {}
#     policies = ls.load_policies_csv(policy_name_file)
#     logger.info('Processing %d policies', len(policies))
#
#     tgt_policies = ac.get_all_alert_policies(tgt_api_key, tgt_region)['policies']
#     tgt_policies_by_name = {p['name']: p for p in tgt_policies}
#     tgt_conditions = {}  # Dictionary to store conditions by (policy_name, condition_name)
#     for policy in tgt_policies:
#         # Fetch conditions for each policy using type-specific methods
#         for cond_type in condition_types:
#             if cond_type == 'app_conditions':
#                 conditions = ac.get_app_conditions(tgt_api_key, policy['id'], tgt_region)[ac.CONDITIONS]
#             elif cond_type == 'nrql_conditions':
#                 conditions = ac.get_nrql_conditions(tgt_api_key, tgt_acct_id, policy['id'], tgt_region)['conditions']
#             elif cond_type == 'ext_svc_conditions':
#                 conditions = ac.get_extsvc_conditions(tgt_api_key, policy['id'], tgt_region)[ac.EXTSVC_CONDITIONS]
#             elif cond_type == 'infra_conditions':
#                 conditions = ac.get_infra_conditions(tgt_api_key, policy['id'], tgt_region)['conditions']  # Adjust if method exists
#             elif cond_type == 'loc_failure_conditions':
#                 conditions = ac.get_loc_failure_conditions(tgt_api_key, policy['id'], tgt_region)['conditions']  # Adjust if method exists
#             elif cond_type == 'synth_conditions':
#                 conditions = ac.get_synth_conditions(tgt_api_key, policy['id'], tgt_region)['conditions']  # Adjust if method exists
#             else:
#                 continue
#             for cond in conditions:
#                 tgt_conditions[(policy['name'], cond['name'])] = cond
#
#     for policy in policies:
#         policy_name = policy['name']
#         if reuse_existing and policy_name in tgt_policies_by_name:
#             logger.info(f"Policy '{policy_name}' exists, reusing it.")
#             tgt_policy_id = tgt_policies_by_name[policy_name]['id']
#         else:
#             result = ac.create_policy(tgt_api_key, policy_name, tgt_region)
#             if 'policy' in result:
#                 tgt_policy_id = result['policy']['id']
#             else:
#                 logger.error(f"Failed to create policy '{policy_name}'.")
#                 continue
#
#         logger.info('Migrating conditions for policy %s', policy_name)
#         migrators = {
#             'app_conditions': app_conditions.AppConditionsMigrator(),
#             'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
#             'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),
#             'infra_conditions': infra_conditions.InfraConditionsMigrator(),
#             'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
#             'synth_conditions': synth_conditions.SynthConditionsMigrator(),
#         }
#         for cond_type in condition_types:
#             migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region, tgt_acct_id, tgt_api_key, tgt_region, tgt_policy_id, match_source_state, reuse_existing, tgt_conditions)
#     policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
#     ls.save_status_csv(policy_cond_file, all_alert_status, cs.ConditionStatus)
#     logger.info('Created %s', policy_cond_file)
# [Update migrator classes in library/migrator/*.py to accept reuse_existing and tgt_conditions_by_name]

def migrate_conditions(policy_name_file, entity_file, src_acct_id, src_region, tgt_acct_id, tgt_region, src_api_key, tgt_api_key, condition_types, use_local, match_source_state, reuse_existing=False):
    all_alert_status = {}
    policies = ls.load_policies_csv(policy_name_file)
    logger.info('Processing %d policies', len(policies))

    tgt_policies = ac.get_all_alert_policies(tgt_api_key, tgt_region)['policies']
    tgt_policies_by_name = {p['name']: p for p in tgt_policies}
    tgt_conditions = {}  # Dictionary to store conditions by (policy_name, condition_name)
    for policy in tgt_policies:
        for cond_type in condition_types:
            if cond_type == 'app_conditions':
                conditions = ac.get_app_conditions(tgt_api_key, policy['id'], tgt_region)[ac.CONDITIONS]
            elif cond_type == 'nrql_conditions':
                conditions = ac.get_nrql_conditions(tgt_api_key, tgt_acct_id, policy['id'], tgt_region)['conditions']
            elif cond_type == 'ext_svc_conditions':
                conditions = ac.get_extsvc_conditions(tgt_api_key, policy['id'], tgt_region)[ac.EXTSVC_CONDITIONS]
            elif cond_type == 'infra_conditions':
                conditions = ac.get_infra_conditions(tgt_api_key, policy['id'], tgt_region)[ac.INFRA_CONDITIONS]
            elif cond_type == 'loc_failure_conditions':
                conditions = ac.get_location_failure_conditions(tgt_api_key, policy['id'], tgt_region)[ac.LOCATION_FAILURE_CONDITIONS]
            elif cond_type == 'synth_conditions':
                conditions = ac.get_synthetic_conditions(tgt_api_key, policy['id'], tgt_region)[ac.SYNTH_CONDITIONS]
            else:
                continue
            for cond in conditions:
                tgt_conditions[(policy['name'], cond['name'])] = cond

    # Load source policies as a dictionary by name
    src_policies = {p['name']: p for p in ls.load_policies_csv(policy_name_file)}

    for policy in policies:
        policy_name = policy['name']
        print(f"src_policy for {policy_name}: {policy}")
        logger.debug(f"Processing policy: {policy_name}, policy dict: {policy}")
        if reuse_existing and policy_name in tgt_policies_by_name:
            logger.info(f"Policy '{policy_name}' exists, reusing it.")
            tgt_policy = tgt_policies_by_name[policy_name]
            tgt_policy_id = tgt_policy['id']
        else:
            result = ac.create_alert_policy(tgt_api_key, policy, tgt_region)
            if 'policy' in result:
                tgt_policy = result['policy']
                tgt_policy_id = tgt_policy['id']
            else:
                logger.error(f"Failed to create policy '{policy_name}'.")
                continue

        logger.info('Migrating conditions for policy %s', policy_name)
        # Use the full source policy dictionary, fallback to current policy if not found
        src_policy = src_policies.get(policy_name, policy)  # Use the current policy dict as fallback
        logger.debug(f"src_policy for {policy_name}: {src_policy}")
        migrators = {
            'app_conditions': app_conditions.AppConditionsMigrator(),
            'nrql_conditions': nrql_conditions.NrqlConditionsMigrator(),
            'ext_svc_conditions': ext_conditions.ExtsvcConditionsMigrator(),
            'infra_conditions': infra_conditions.InfraConditionsMigrator(),
            'loc_failure_conditions': loc_conditions.LocFailureConditionsMigrator(),
            'synth_conditions': synth_conditions.SynthConditionsMigrator(),
        }
        for cond_type in condition_types:
            migrators[cond_type].migrate(all_alert_status, policy_name, src_acct_id, src_api_key, src_region, src_policy,
                                        tgt_acct_id, tgt_api_key, tgt_region, tgt_policy, match_source_state,
                                        reuse_existing, tgt_conditions)
    policy_cond_file = f'{src_acct_id}_{os.path.basename(policy_name_file)}_{tgt_acct_id}_conditions.csv'
    ls.save_status_csv(policy_cond_file, all_alert_status, cs.ConditionStatus)
    logger.info('Created %s', policy_cond_file)

def main():
    parser = argparse.ArgumentParser(description='Migrate conditions between accounts')
    parser.add_argument('--sourceAccount', nargs=1, type=str, required=True, help='Source account ID')
    parser.add_argument('--sourceApiKey', nargs=1, type=str, help='Source API key or set ENV_SOURCE_API_KEY')
    parser.add_argument('--sourceRegion', nargs=1, type=str, default=['us'], help='Source region (us or eu)')
    parser.add_argument('--targetAccount', nargs=1, type=str, required=True, help='Target account ID')
    parser.add_argument('--targetApiKey', nargs=1, type=str, help='Target API key or set ENV_TARGET_API_KEY')
    parser.add_argument('--targetRegion', nargs=1, type=str, default=['us'], help='Target region (us or eu)')
    parser.add_argument('--fromFile', nargs=1, type=str, required=True, help='CSV file with list of policies')
    parser.add_argument('--app_conditions', action='store_true', help='Migrate APM app conditions')
    parser.add_argument('--nrql_conditions', action='store_true', help='Migrate NRQL conditions')
    parser.add_argument('--ext_svc_conditions', action='store_true', help='Migrate external service conditions')
    parser.add_argument('--infra_conditions', action='store_true', help='Migrate infrastructure conditions')
    parser.add_argument('--loc_failure_conditions', action='store_true', help='Migrate location failure conditions')
    parser.add_argument('--all', action='store_true', help='Migrate all condition types')
    parser.add_argument('--useLocal', action='store_true', help='Use local JSON instead of API')
    parser.add_argument('--matchSourceState', action='store_true', help='Match source condition enabled/disabled state')

    args = parser.parse_args()

    src_api_key = utils.ensure_source_api_key(args)
    if not src_api_key:
        utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
    tgt_api_key = utils.ensure_target_api_key(args)
    if not tgt_api_key:
        utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')

    condition_types = []
    if args.all:
        condition_types = ALL_CONDITIONS
    else:
        if args.app_conditions:
            condition_types.append('app_conditions')
        if args.nrql_conditions:
            condition_types.append('nrql_conditions')
        if args.ext_svc_conditions:
            condition_types.append('ext_svc_conditions')
        if args.infra_conditions:
            condition_types.append('infra_conditions')
        if args.loc_failure_conditions:
            condition_types.append('loc_failure_conditions')

    if not condition_types:
        logger.error('No condition types specified. Use --all or specify individual types.')
        exit(1)

    # migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
    #                    args.targetAccount[0], args.targetRegion[0] if args.targetRegion else args.sourceRegion[0],
    #                    src_api_key, args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
    #                    condition_types, args.useLocal, args.matchSourceState)

    migrate_conditions(args.fromFile[0], None, args.sourceAccount[0], args.sourceRegion[0],
                       args.targetAccount[0], args.targetRegion[0] if args.targetRegion else args.sourceRegion[0],
                       src_api_key, args.targetApiKey[0] if args.targetApiKey else tgt_api_key,
                       condition_types, args.useLocal, args.matchSourceState, args.reuseExisting)

if __name__ == '__main__':
    main()