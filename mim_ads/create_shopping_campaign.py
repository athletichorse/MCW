import sys, json
sys.path.insert(0, '/home/user/MCW/mim_ads')
from ads import q, call, state, save_state, errors
s = state(); cid = s['campaign']; cu = s['customer']
C = f'customers/{cu}'
existing = q("SELECT campaign.id, campaign.name, campaign.status FROM campaign WHERE campaign.name = 'MIM | Shopping | Winter | Cairo upscale' AND campaign.status != 'REMOVED'")
if existing: raise SystemExit('already exists')
mc = q("SELECT product_link.merchant_center.merchant_center_id FROM product_link")[0]['productLink']['merchantCenter']['merchantCenterId']
crit = q(f"SELECT campaign.id, campaign_criterion.type, campaign_criterion.negative, campaign_criterion.location.geo_target_constant, campaign_criterion.proximity.geo_point.latitude_in_micro_degrees, campaign_criterion.proximity.geo_point.longitude_in_micro_degrees, campaign_criterion.proximity.radius, campaign_criterion.proximity.radius_units, campaign_criterion.language.language_constant FROM campaign_criterion WHERE campaign.id={cid} AND campaign_criterion.type IN ('LOCATION','PROXIMITY')")
B, CAMP, AG = f'{C}/campaignBudgets/-1', f'{C}/campaigns/-2', f'{C}/adGroups/-3'
ops = [
 {'campaignBudgetOperation': {'create': {'resourceName': B, 'name': 'MIM Shopping budget 30', 'amountMicros': '30000000', 'deliveryMethod': 'STANDARD', 'explicitlyShared': False}}},
 {'campaignOperation': {'create': {'resourceName': CAMP, 'name': 'MIM | Shopping | Winter | Cairo upscale', 'status': 'PAUSED',
   'advertisingChannelType': 'SHOPPING', 'campaignBudget': B,
   'shoppingSetting': {'merchantId': str(mc), 'feedLabel': 'EG', 'campaignPriority': 0},
   'targetSpend': {'cpcBidCeilingMicros': '5000000'},
   'networkSettings': {'targetGoogleSearch': True, 'targetSearchNetwork': False, 'targetContentNetwork': False, 'targetPartnerSearchNetwork': False},
   'geoTargetTypeSetting': {'positiveGeoTargetType': 'PRESENCE'},
   'containsEuPoliticalAdvertising': 'DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING'}}},
]
for x in crit:
    c = x['campaignCriterion']; new = {'campaign': CAMP}
    if c.get('negative'): new['negative'] = True
    if 'location' in c: new['location'] = c['location']
    elif 'proximity' in c: new['proximity'] = c['proximity']
    else: continue
    ops.append({'campaignCriterionOperation': {'create': new}})
ops.append({'adGroupOperation': {'create': {'resourceName': AG, 'campaign': CAMP, 'name': 'All in season products', 'type': 'SHOPPING_PRODUCT_ADS', 'status': 'ENABLED'}}})
ops.append({'adGroupAdOperation': {'create': {'adGroup': AG, 'status': 'ENABLED', 'ad': {'shoppingProductAd': {}}}}})
summer = set(json.load(open('/home/user/MCW/.secrets/summer_product_ids.json')))
items = [x['shoppingProduct']['itemId'] for x in q(f"SELECT shopping_product.item_id FROM shopping_product WHERE campaign.id={cid}")]
excl = sorted({i.lower() for i in items if i.split('_')[2] in summer})
ROOT = f'{C}/adGroupCriteria/-3~-10'
ops.append({'adGroupCriterionOperation': {'create': {'resourceName': ROOT, 'adGroup': AG, 'status': 'ENABLED', 'listingGroup': {'type': 'SUBDIVISION'}}}})
for i, it in enumerate(excl):
    ops.append({'adGroupCriterionOperation': {'create': {'adGroup': AG, 'negative': True, 'listingGroup': {'type': 'UNIT', 'parentAdGroupCriterion': ROOT, 'caseValue': {'productItemId': {'value': it}}}}}})
ops.append({'adGroupCriterionOperation': {'create': {'adGroup': AG, 'status': 'ENABLED', 'cpcBidMicros': '3000000', 'listingGroup': {'type': 'UNIT', 'parentAdGroupCriterion': ROOT, 'caseValue': {'productItemId': {}}}}}})
print('ops', len(ops), 'criteria copied', len(crit), 'summer excluded', len(excl))
r = call('googleAds:mutate', {'mutateOperations': ops})
if errors(r): raise SystemExit('FAILED ' + errors(r)[:800])
new_c = r['mutateOperationResponses'][1]['campaignResult']['resourceName']
s['shopping_campaign'] = new_c.split('/')[-1]; save_state(s)
print('created paused')
