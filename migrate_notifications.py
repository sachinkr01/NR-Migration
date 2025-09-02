import os
import argparse
import time
import fetchnotifications as fetchnotifications
import fetchworkflows as fetchworkflows
import library.clients.notificationsclient as notificationsclient
import library.clients.workflowsclient as workflowsclient
import library.localstore as store
import library.migrationlogger as m_logger
import library.utils as utils

logger = m_logger.get_logger(os.path.basename(__file__))
nc = notificationsclient.NotificationsClient()
wc = workflowsclient.WorkflowsClient()

def print_args(args, src_api_key, src_region, tgt_api_key, tgt_region):
    logger.info("Using sourceAccount : " + str(args.sourceAccount[0]))
    logger.info("Using sourceApiKey : " + len(src_api_key[:-4])*"*"+src_api_key[-4:])
    logger.info("sourceRegion : " + src_region)
    logger.info("Using targetAccount : " + str(args.targetAccount[0]))
    logger.info("Using targetApiKey : " + len(tgt_api_key[:-4]) * "*" + tgt_api_key[-4:])
    logger.info("targetRegion : " + tgt_region)

def configure_parser():
    parser = argparse.ArgumentParser(description='Migrate Notifications')
    parser.add_argument('--sourceAccount', nargs=1, type=int, required=True, help='Source accountId')
    parser.add_argument('--sourceApiKey', nargs=1, type=str, required=True, help='Source account API Key or \
                                                                        set environment variable ENV_SOURCE_API_KEY')
    parser.add_argument('--sourceRegion', type=str, nargs=1, required=False, help='sourceRegion us(default) or eu')
    parser.add_argument('--targetAccount', nargs=1, type=int, required=True, help='Target accountId')
    parser.add_argument('--targetApiKey', nargs=1, type=str, required=True, help='Target API Key, \
                                                                    or set environment variable ENV_TARGET_API_KEY')
    parser.add_argument('--targetRegion', type=str, nargs=1, required=False, help='targetRegion us(default) or eu')
    return parser

def create_destination(destination, tgt_acct, tgt_api_key, tgt_region, reuse_existing=False):
    if destination['type'] in notificationsclient.SUPPORTED_DESTINATIONS:
        tgt_dests = nc.get_all_destinations(tgt_api_key, tgt_region, tgt_acct)
        tgt_dests_by_name = {d['name']: d for d in tgt_dests}
        if reuse_existing and destination['name'] in tgt_dests_by_name:
            logger.info(f"Destination '{destination['name']}' exists, reusing it.")
            return tgt_dests_by_name[destination['name']]
        logger.info(f"Creating destination: {destination['name']} of type {destination['type']}")
        result = nc.create_destination(destination, tgt_api_key, tgt_acct, tgt_region)
        if 'response' in result and result['response']['data']['aiNotificationsCreateDestination']['error'] is None:
            logger.info(f"Created destination: {destination['name']} with id {destination.get('id')}")
            if 'auth' in destination.get('properties', {}):
                logger.warning(f"Destination '{destination['name']}' created; verify auth credentials manually.")
            return destination
        else:
            logger.error(f"Failed to create destination: {result.get('error', 'Unknown error')}")
        time.sleep(1)
    else:
        logger.warn(f"Unsupported destination type: {destination['type']}")
    return None

# def create_channel(channel, tgt_acct, tgt_api_key, tgt_region):
#     if channel['type'] in notificationsclient.SUPPORTED_CHANNELS:
#         log.info(f"Creating channel: {channel['name']} of type {channel['type']}")
#         result = nc.create_channel(channel, tgt_api_key, tgt_acct, tgt_region)
#         if 'response' in result and result['response']['data']['aiNotificationsCreateChannel']['error'] is None:
#             log.info(f"Created channel: {channel['name']} with id {channel.get('id')}")
#         else:
#             log.error(f"Failed to create channel: {result.get('response', {}).get('data', {}).get('aiNotificationsCreateChannel', {}).get('error', 'Unknown error')}")
#         time.sleep(1)
#     else:
#         log.warn(f"Unsupported channel type: {channel['type']}, for channel: {channel['name']}")
def create_channel(channel, tgt_acct, tgt_api_key, tgt_region, destinations_by_source_id, reuse_existing=False):
    if channel['type'] in notificationsclient.SUPPORTED_CHANNELS:
        tgt_channels = nc.get_all_channels(tgt_api_key, tgt_region)
        tgt_chan_by_name = {c['name']: c for c in tgt_channels}
        if reuse_existing and channel['name'] in tgt_chan_by_name:
            logger.info(f"Channel '{channel['name']}' exists, reusing it.")
            return tgt_chan_by_name[channel['name']]
        logger.info(f"Creating channel: {channel['name']} of type {channel['type']}")
        dest_id = destinations_by_source_id.get(channel.get('destinationId'), channel.get('destinationId'))
        result = nc.create_channel(channel, tgt_api_key, tgt_acct, tgt_region, dest_id)
        if 'response' in result and result['response']['data']['aiNotificationsCreateChannel']['error'] is None:
            logger.info(f"Created channel: {channel['name']} with id {channel.get('id')}")
            return channel
        else:
            logger.error(f"Failed to create channel: {result.get('error', 'Unknown error')}")
        time.sleep(1)
    else:
        logger.warn(f"Unsupported channel type: {channel['type']}")
    return None
def create_workflow(workflow, tgt_acct, tgt_api_key, tgt_region, channels_by_source_id, reuse_existing=False):
    tgt_workflows = wc.get_all_workflows(tgt_api_key, tgt_region)
    tgt_wf_by_name = {w['name']: w for w in tgt_workflows}
    if reuse_existing and workflow['name'] in tgt_wf_by_name:
        logger.info(f"Workflow '{workflow['name']}' exists, reusing it.")
        return tgt_wf_by_name[workflow['name']]
    logger.info(f"Creating workflow: {workflow['name']}")
    workflow['destinationConfigurations'] = [{'channelId': channels_by_source_id.get(dc['channelId'], dc['channelId']), 'name': dc['name'], 'notificationTriggers': dc['notificationTriggers'], 'type': dc['type']} for dc in workflow.get('destinationConfigurations', [])]
    result = wc.create_workflow(workflow, tgt_api_key, tgt_acct, tgt_region)
    if 'response' in result and len(result['response']['data']['aiWorkflowsCreateWorkflow']['errors']) == 0:
        logger.info(f"Created workflow: {workflow['name']} with id {workflow.get('id')}")
        return workflow
    else:
        logger.error(f"Failed to create workflow: {result.get('error', 'Unknown error')}")
    time.sleep(1)
    return None

# def migrate_destinations(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region):
#     log.info('Destinations migration started.')
#     destinations_by_source_id = fetchnotifications.fetch_destinations(src_api_key, src_acct, src_region)
#     tgt_destinations = nc.query(nc.destinations, tgt_api_key, tgt_acct, tgt_region, None)
#     tgt_dest_by_name_type = {}
#     if 'response' in tgt_destinations and 'aiNotifications' in tgt_destinations['response']['data']['actor']['account']:
#         for dest in tgt_destinations['response']['data']['actor']['account']['aiNotifications']['destinations']['entities']:
#             key = f"{dest['type']}-{dest['name']}"
#             tgt_dest_by_name_type[key] = dest
#     for src_id, destination in destinations_by_source_id.items():
#         log.info(f"Destination name: {destination['name']}")
#         key = f"{destination['type']}-{destination['name']}"
#         if key in tgt_dest_by_name_type:
#             log.info(f"Destination '{destination['name']}' (type: {destination['type']}) already exists; mapping ID.")
#             destination['id'] = tgt_dest_by_name_type[key]['id']
#             destination['targetDestinationId'] = tgt_dest_by_name_type[key]['id']
#             continue
#         create_destination(destination, tgt_acct, tgt_api_key, tgt_region)
#     log.info('Destinations migration complete.')
#     return destinations_by_source_id
#
# def migrate_channels(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, destinations_by_source_id):
#     log.info('Channels migration started.')
#     channels_by_source_id = fetchnotifications.fetch_channels(src_api_key, src_acct, src_region)
#     tgt_channels = nc.query(nc.channels, tgt_api_key, tgt_acct, tgt_region, None)
#     tgt_chan_by_name_type = {}
#     if 'response' in tgt_channels and 'aiNotifications' in tgt_channels['response']['data']['actor']['account']:
#         for chan in tgt_channels['response']['data']['actor']['account']['aiNotifications']['channels']['entities']:
#             key = f"{chan['type']}-{chan['name']}"
#             tgt_chan_by_name_type[key] = chan
#     for src_id, channel in channels_by_source_id.items():
#         log.info(f"Channel name: {channel['name']}")
#         key = f"{channel['type']}-{channel['name']}"
#         if key in tgt_chan_by_name_type:
#             log.info(f"Channel '{channel['name']}' (type: {channel['type']}) already exists; mapping ID.")
#             channel['id'] = tgt_chan_by_name_type[key]['id']
#             channel['targetChannelId'] = tgt_chan_by_name_type[key]['id']
#             continue
#         log.info(f"Mutating destination id for target account: {tgt_acct}")
#         source_destination_id = channel['destinationId']
#         if source_destination_id in destinations_by_source_id:
#             if 'targetDestinationId' in destinations_by_source_id[source_destination_id]:
#                 channel['destinationId'] = destinations_by_source_id[source_destination_id]['targetDestinationId']
#                 log.info(f"Substituting destination id: {source_destination_id} with id: {channel['destinationId']}")
#                 create_channel(channel, tgt_acct, tgt_api_key, tgt_region)
#             else:
#                 log.error(f"Target destination id unavailable for source destination: {source_destination_id}")
#         else:
#             log.error(f"Source destination id {source_destination_id} not found for channel {channel['name']}")
#     log.info('Channels migration complete.')
#     return channels_by_source_id
#
# def migrate_workflows(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, channels_by_source_id, policies_by_source_id):
#     log.info('Workflows migration started.')
#     workflows_by_source_id = fetchworkflows.fetch_workflows(src_api_key, src_acct, src_region)
#     tgt_workflows = wc.query(wc.workflows, tgt_api_key, tgt_acct, tgt_region, None)
#     tgt_wf_by_name = {}
#     if 'response' in tgt_workflows and 'aiWorkflows' in tgt_workflows['response']['data']['actor']['account']:
#         for wf in tgt_workflows['response']['data']['actor']['account']['aiWorkflows']['workflows']['entities']:
#             tgt_wf_by_name[wf['name']] = wf
#     for src_id, workflow in workflows_by_source_id.items():
#         hasError = False
#         wf_name = workflow['name'] + ' (Migrated)'
#         if wf_name in tgt_wf_by_name:
#             log.info(f"Workflow '{wf_name}' already exists; mapping ID.")
#             workflows_by_source_id[src_id] = tgt_wf_by_name[wf_name]['id']
#             continue
#         workflow['name'] = wf_name
#         log.info(f"Workflow name: {wf_name}")
#         log.info(f"Enriching destination configurations for target account: {tgt_acct}")
#         if 'destinationConfigurations' in workflow:
#             workflow['destinationConfigurations'][:] = [dc for dc in workflow['destinationConfigurations'] if dc['type'] in notificationsclient.SUPPORTED_DESTINATIONS]
#             if len(workflow['destinationConfigurations']) < 1:
#                 log.warning(f"Workflow name: {wf_name} does not contain a supported destination")
#                 continue
#             for destination_configuration in workflow['destinationConfigurations']:
#                 if 'channelId' in destination_configuration:
#                     source_channel_id = destination_configuration['channelId']
#                     if source_channel_id in channels_by_source_id:
#                         channel = channels_by_source_id[source_channel_id]
#                         if 'targetChannelId' in channel:
#                             destination_configuration['channelId'] = channel['targetChannelId']
#                             destination_configuration['targetChannelId'] = channel['targetChannelId']
#                             log.info(f"Target channel id: {destination_configuration['channelId']} found for source channel id: {source_channel_id}")
#                         else:
#                             hasError = True
#                             log.error(f"Target channel id unavailable for source channel id: {source_channel_id} with type: {channel['type']}")
#                     else:
#                         hasError = True
#                         log.error(f"Source channel id: {source_channel_id} unavailable")
#         else:
#             hasError = True
#             log.info(f"Workflow name: {wf_name} with id: {workflow['id']} has no destinationConfigurations")
#         log.info(f"Enriching issues filter for target account: {tgt_acct}")
#         if "issuesFilter" in workflow:
#             workflow['issuesFilter']['targetAccountId'] = int(tgt_acct)
#             for predicate in workflow['issuesFilter']['predicates']:
#                 if predicate['attribute'] == 'labels.policyIds':
#                     targetValues = []
#                     for source_policy_id in predicate['values']:
#                         if int(source_policy_id) in policies_by_source_id:
#                             policy = policies_by_source_id[int(source_policy_id)]
#                             if 'targetPolicyId' in policy:
#                                 targetValues.append(str(policy['targetPolicyId']))
#                                 log.info(f"Target policy id: {policy['targetPolicyId']} found for source policy id: {source_policy_id}")
#                             else:
#                                 hasError = True
#                                 log.error(f"Target policy id unavailable for source policy id: {source_policy_id}")
#                         else:
#                             hasError = True
#                             log.error(f"Target policy id unavailable for source policy id: {source_policy_id}")
#                     if len(targetValues) > 0:
#                         predicate['values'] = targetValues
#                         predicate['targetValues'] = targetValues
#                     else:
#                         hasError = True
#                         log.error(f"No valid target policy IDs for workflow {wf_name}")
#                 else:
#                     log.debug(f"Ignoring predicate {predicate}")
#         else:
#             hasError = True
#             log.info(f"Workflow name: {wf_name} with id: {workflow['id']} has no issuesFilter")
#         if not hasError:
#             for attempt in range(2):
#                 try:
#                     create_workflow(workflow, tgt_acct, tgt_api_key, tgt_region)
#                     if 'id' in workflow:
#                         workflows_by_source_id[src_id] = workflow['id']
#                         break
#                     else:
#                         log.error(f"No ID returned for workflow {wf_name}")
#                         break
#                 except Exception as e:
#                     if 'DUPLICATE' in str(e).upper() and attempt == 0:
#                         new_name = wf_name + f'_copy{attempt+1}'
#                         log.info(f"Duplicate detected; retrying with name: {new_name}")
#                         workflow['name'] = new_name
#                     else:
#                         log.error(f"Failed to create workflow '{wf_name}': {e}")
#                         break
#     log.info('Workflows migration complete.')
#     return workflows_by_source_id


# [Existing imports and functions remain unchanged]

# def migrate_destinations(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, reuse_existing=False):
#     destinations = fetchnotifications.fetch_destinations(src_acct, src_api_key, src_region)
#     tgt_destinations = nc.get_all_destinations(tgt_api_key, tgt_region)
#     tgt_dest_by_name = {d['name']: d for d in tgt_destinations}
#
#     destinations_by_source_id = {}
#     for dest in destinations:
#         if reuse_existing and dest['name'] in tgt_dest_by_name:
#             logger.info(f"Destination '{dest['name']}' already exists, reusing it.")
#             destinations_by_source_id[dest['id']] = tgt_dest_by_name[dest['name']]
#             continue
#         result = nc.create_destination(dest, tgt_api_key, tgt_acct, tgt_region)
#         if 'id' in dest:
#             destinations_by_source_id[dest['id']] = dest
#     return destinations_by_source_id
# def migrate_destinations(source_account, src_api_key, src_region, target_account, tgt_api_key, tgt_region, reuse_existing=False):
#     destinations = store.load_notification_destinations(source_account)
#     tgt_dests = nc.get_all_destinations(tgt_api_key, tgt_region, target_account)
#     tgt_dests_by_name = {d['name']: d for d in tgt_dests}
#     destinations_by_source_id = {}
#     for dest_id, dest in destinations.items():
#         if reuse_existing and dest['name'] in tgt_dests_by_name:
#             logger.info(f"Destination '{dest['name']}' exists, reusing it.")
#             destinations_by_source_id[dest_id] = tgt_dests_by_name[dest['name']]
#             continue
#         created_dest = nc.create_destination(dest, tgt_api_key, target_account, tgt_region, reuse_existing)
#         if created_dest:
#             destinations_by_source_id[dest_id] = created_dest
#     return destinations_by_source_id
def migrate_destinations(source_account, src_api_key, src_region, target_account, tgt_api_key, tgt_region, reuse_existing=False):
    destinations = store.load_notification_destinations(source_account)
    destinations_by_source_id = {}
    for dest_id, dest in destinations.items():
        created_dest = create_destination(dest, target_account, tgt_api_key, tgt_region, reuse_existing)
        if created_dest:
            destinations_by_source_id[dest_id] = created_dest
    return destinations_by_source_id
# def migrate_channels(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, destinations_by_source_id, reuse_existing=False):
#     channels = fetchchannels.fetch_channels(src_acct, src_api_key, src_region)
#     tgt_channels = nc.get_all_channels(tgt_api_key, tgt_region)
#     tgt_chan_by_name = {c['name']: c for c in tgt_channels}
#
#     channels_by_source_id = {}
#     for chan in channels:
#         if reuse_existing and chan['name'] in tgt_chan_by_name:
#             logger.info(f"Channel '{chan['name']}' already exists, reusing it.")
#             channels_by_source_id[chan['id']] = tgt_chan_by_name[chan['name']]
#             continue
#         result = nc.create_channel(chan, tgt_api_key, tgt_acct, tgt_region, destinations_by_source_id.get(chan['destinationId']))
#         if 'id' in chan:
#             channels_by_source_id[chan['id']] = chan
#     return channels_by_source_id
def migrate_channels(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, destinations_by_source_id, reuse_existing=False):
    channels = store.load_alert_channels(src_acct)  # Changed from fetchchannels.fetch_channels
    channels_by_source_id = {}
    for chan in channels.get('channels_by_id', {}).values():
        created_chan = create_channel(chan, tgt_acct, tgt_api_key, tgt_region, destinations_by_source_id, reuse_existing)
        if created_chan and 'id' in created_chan:
            channels_by_source_id[created_chan['id']] = created_chan
    return channels_by_source_id

# # def migrate_workflows(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, channels_by_source_id, policies_by_source_id, reuse_existing=False):
# #     workflows = fetchworkflows.fetch_workflows(src_acct, src_api_key, src_region)
# #     tgt_workflows = wc.get_all_workflows(tgt_api_key, tgt_region)
# #     tgt_wf_by_name = {w['name']: w for w in tgt_workflows}
# #
# #     workflows_by_source_id = {}
# #     for wf in workflows:
# #         if reuse_existing and wf['name'] in tgt_wf_by_name:
# #             logger.info(f"Workflow '{wf['name']}' already exists, reusing it.")
# #             workflows_by_source_id[wf['id']] = tgt_wf_by_name[wf['name']]
# #             continue
#         # Adjust workflow data with mapped channel and policy IDs
#         wf['destinationConfigurations'] = [{'channelId': channels_by_source_id.get(dc['channelId'], dc['channelId']), 'name': dc['name'], 'notificationTriggers': dc['notificationTriggers'], 'type': dc['type']} for dc in wf.get('destinationConfigurations', [])]
#         wf['issuesFilter'] = {'accountId': tgt_acct, 'id': tgt_wf_by_name.get(wf['name'], {}).get('issuesFilter', {}).get('id'), 'name': wf.get('issuesFilter', {}).get('name', ISSUES_FILTER_DEFAULT_NAME), 'predicates': wf.get('issuesFilter', {}).get('predicates', []), 'type': wf.get('issuesFilter', {}).get('type')}
#         result = wc.create_workflow(wf, tgt_api_key, tgt_acct, tgt_region)
#         if 'id' in wf:
#             workflows_by_source_id[wf['id']] = wf
#     return workflows_by_source_id

def migrate_workflows(src_acct, src_api_key, src_region, tgt_acct, tgt_api_key, tgt_region, channels_by_source_id, policies_by_source_id, reuse_existing=False):
    workflows = store.load_workflows(src_acct)  # Changed from fetchworkflows.fetch_workflows
    workflows_by_source_id = {}
    for wf in workflows.get('workflows', []):
        created_wf = create_workflow(wf, tgt_acct, tgt_api_key, tgt_region, channels_by_source_id, reuse_existing)
        if created_wf and 'id' in created_wf:
            workflows_by_source_id[created_wf['id']] = created_wf
    return workflows_by_source_id
def get_policies_by_source_id(source_account, tgt_api_key, tgt_region):
    data = store.load_alert_policies(source_account)
    if (data is None) or ('policies' not in data):
        logger.error('No policies found in local store')
        utils.error_message_and_exit(f'No policies found for sourceAccount {source_account}. Please ensure you have run store_policies.py.')
    policies_by_source_id = {policy['id']: policy for policy in data['policies']}
    from library.clients.alertsclient import AlertsClient
    ac = AlertsClient()
    tgt_policies = ac.get_all_alert_policies(tgt_api_key, tgt_region)
    for src_id, src_policy in policies_by_source_id.items():
        for tgt_policy in tgt_policies['policies']:
            if tgt_policy['name'] == src_policy['name'] and 'targetPolicyId' not in src_policy:
                src_policy['targetPolicyId'] = tgt_policy['id']
                logger.info(f"Mapped existing target policy '{tgt_policy['name']}' to source ID {src_id}")
    return policies_by_source_id

def main():
    parser = configure_parser()
    args = parser.parse_args()
    src_api_key = utils.ensure_source_api_key(args)
    if not src_api_key:
        utils.error_and_exit('source_api_key', 'ENV_SOURCE_API_KEY')
    tgt_api_key = utils.ensure_target_api_key(args)
    if not tgt_api_key:
        utils.error_and_exit('target_api_key', 'ENV_TARGET_API_KEY')
    src_region = utils.ensure_source_region(args)
    tgt_region = utils.ensure_target_region(args)
    source_account = str(args.sourceAccount[0])
    target_account = str(args.targetAccount[0])
    policies_by_source_id = get_policies_by_source_id(source_account, tgt_api_key, tgt_region)
    print_args(args, src_api_key, src_region, tgt_api_key, tgt_region)
    destinations_by_source_id = migrate_destinations(source_account, src_api_key, src_region, target_account, tgt_api_key, tgt_region)
    channels_by_source_id = migrate_channels(source_account, src_api_key, src_region, target_account, tgt_api_key, tgt_region, destinations_by_source_id)
    workflows_by_source_id = migrate_workflows(source_account, src_api_key, src_region, target_account, tgt_api_key, tgt_region, channels_by_source_id, policies_by_source_id)

if __name__ == '__main__':
    main()