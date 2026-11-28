"""Build the synthetic multi-document motor insurance knowledge base (Phase 2.3).

All people, vehicles, policy numbers, addresses and contact points are fictional. The facts are consistent
with data/synthetic_motor_policy.pdf (which is NOT modified). Output: data/knowledge_base/*.pdf + manifest.json

Usage, from the project root:
    .venv\\Scripts\\python.exe scripts\\build_knowledge_base.py
"""
import hashlib
import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'knowledge_base'
HEADER = 'SYNTHETIC DOCUMENT - Sample Insurer (Fictional) - Not a real insurance contract - Not insurance advice'
POLICY = 'MTR-DEMO-001'
FIXED_DATE = "D:20261128000000+00'00'"      # fixed metadata dates so rebuilt files are byte-identical

# Each document: file name, title, pages; each page: (page heading, [(sub-heading or None, paragraph), ...])
DOCUMENTS = [
    ('motor_policy_schedule.pdf', 'Motor Policy Schedule', [
        ('Policy and insured details', [
            ('Policy', f'Policy number: {POLICY} (fictional). Policy type: Private Car Package Policy. Policy period: '
                       '1 January 2027 to 31 December 2027 (both dates inclusive). Insurer: Sample Insurer (Fictional).'),
            ('Insured', 'Insured (fictional): Asha Demo. Correspondence address (fictional): 12 Example Lane, Sample '
                        'City. Contact details are intentionally omitted from this synthetic document.'),
            ('Insured vehicle', 'Fictiva Compact hatchback (fictional make and model), model year 2024, petrol, five '
                                'seats. Registration number: DEMO-REG-0001. Engine number: ENG-DEMO-0001. Chassis '
                                'number: CHS-DEMO-0001.'),
            ('Permitted use', 'Private use only. Use for hire or reward, ride-hailing, delivery services or any other '
                              'commercial purpose is not permitted under this policy.'),
            ('Persons entitled to drive', 'The insured, or any person driving on the insured\'s order or with the '
                                          'insured\'s permission, provided the driver holds a valid driving licence.'),
        ]),
        ('Sum insured and deductibles', [
            ('Insured declared value', 'Insured declared value (IDV) of the vehicle: INR 600,000. The IDV is the '
                                       'maximum amount payable for a total loss or theft of the vehicle.'),
            ('Accessories', 'Electrical and non-electrical accessories: none declared. No separate accessory sum '
                            'insured applies.'),
            ('Deductibles', 'Compulsory own-damage deductible: INR 1,000 per claim. Voluntary deductible: INR 2,500 '
                            'per claim, in addition to the compulsory deductible. Total deductible for each own-damage '
                            'claim: INR 3,500 (INR 1,000 compulsory plus INR 2,500 voluntary).'),
            ('No Claim Bonus', 'No Claim Bonus (NCB) applied at inception: 20%.'),
        ]),
        ('Cover sections and add-ons purchased', [
            ('Section 1 - Own damage', 'Included. Accidental collision, fire, theft and flood damage are covered '
                                       'subject to the Motor Policy Wording, its exclusions and the deductibles.'),
            ('Section 2 - Third-party liability', 'Included, subject to applicable law and policy terms. No specific '
                                                  'liability limit is stated in this fictional schedule.'),
            ('Section 3 - Personal accident (owner-driver)', 'Included. Capital sum insured: INR 1,500,000.'),
            ('Add-on covers purchased', 'Zero Depreciation - purchased: included for eligible partial-loss repairs, '
                                        'maximum two eligible claims per policy year. Consumables Cover - purchased: '
                                        'included for consumables used in an admissible own-damage repair.'),
            ('Add-on covers not purchased', 'Engine Protection - not purchased. Roadside Assistance - not purchased. '
                                            'Return to Invoice - not purchased. Key Replacement - not purchased. These '
                                            'add-ons are described in the Motor Add-on Covers brochure for information '
                                            'only and do not apply to this policy.'),
        ]),
        ('Document precedence and important notices', [
            ('Policy documents', 'This policy is described by five synthetic documents: this Motor Policy Schedule, '
                                 'the Motor Policy Wording, the Motor Add-on Covers brochure, the Motor Claims '
                                 'Procedure and the Motor Insurance FAQ.'),
            ('Order of precedence', '(1) This Schedule prevails for policy-specific details such as the IDV, '
                                    'deductibles, NCB and add-ons purchased. (2) The Motor Policy Wording prevails for '
                                    'cover, exclusions and conditions. (3) The Motor Claims Procedure sets out claim '
                                    'steps and documents. (4) The Motor Add-on Covers brochure describes add-ons. (5) '
                                    'The Motor Insurance FAQ gives general explanations only. If a general explanation '
                                    'differs from a policy-specific term, the policy-specific term prevails.'),
            ('Claim decisions', 'Claim decisions under this fictional policy are made only by authorized human claims '
                                'staff. Nothing in these documents approves or denies any real claim.'),
            ('Synthetic data', 'This schedule is synthetic portfolio data. It is not an insurance contract and must not '
                               'be relied upon as insurance or legal advice.'),
        ]),
    ]),
    ('motor_policy_wording.pdf', 'Motor Policy Wording', [
        ('Introduction and definitions (part 1)', [
            ('About this wording', f'This Motor Policy Wording applies to policy {POLICY} (fictional) and must be read '
                                   'together with the Motor Policy Schedule. Defined terms have the same meaning '
                                   'wherever they appear.'),
            ('Insured, insured vehicle and policy period', 'Insured: the person named in the Schedule. Insured vehicle: '
                                                           'the vehicle described in the Schedule. Policy period: the '
                                                           'period shown in the Schedule.'),
            ('Insured declared value (IDV)', 'The value shown in the Schedule (INR 600,000 for MTR-DEMO-001). The IDV '
                                             'is the maximum amount payable for a total loss or theft.'),
            ('Insured event', 'A sudden, accidental and external event covered under Section 1: accidental collision, '
                              'fire, theft or flood.'),
            ('Driver', 'Any person driving the insured vehicle with the insured\'s permission who holds a valid driving '
                       'licence for that class of vehicle.'),
        ]),
        ('Definitions (part 2)', [
            ('Partial loss and total loss', 'Partial loss: damage that can be economically repaired. Total loss: the '
                                            'vehicle is stolen and not recovered, or the estimated cost of repair '
                                            'exceeds 75% of the IDV (a constructive total loss).'),
            ('Deductibles', 'Compulsory deductible: the fixed part of each own-damage claim borne by the insured (INR '
                            '1,000 per claim for MTR-DEMO-001). Voluntary deductible: an additional amount the insured '
                            'agreed to bear (INR 2,500 per claim for MTR-DEMO-001), applied in addition to the '
                            'compulsory deductible.'),
            ('Depreciation', 'The reduction applied to the cost of replacement parts in a partial-loss claim, unless '
                             'the Zero Depreciation add-on applies.'),
            ('Consumables', 'Items such as engine oil, coolant, brake fluid, nuts, bolts and clips that are used up '
                            'during a repair.'),
            ('Network garage', 'A repairer approved by the insurer for cashless repairs.'),
        ]),
        ('Section 1 - Own damage: what is covered', [
            ('Insured events', 'We cover loss of or damage to the insured vehicle caused by an insured event: '
                               'accidental collision, fire, theft and flood. Cover is subject to the exclusions, '
                               'conditions and deductibles in this Wording and the Schedule.'),
            ('Flood', 'Direct flood damage, such as water damage to the interior, electrical wiring and bodywork caused '
                      'by inundation, is covered under own damage.'),
            ('Towing', 'Reasonable towing charges to the nearest garage after an insured event are reimbursed up to '
                       'INR 1,500 per claim under own damage. This is separate from the Roadside Assistance add-on, '
                       'which is not purchased under this policy.'),
            ('Accessories', 'Accessories are covered only if declared in the Schedule. No accessories are declared for '
                            'MTR-DEMO-001.'),
        ]),
        ('Section 1 - Basis of claim settlement', [
            ('Partial loss', 'We pay the reasonable cost of repair less the applicable deductibles. Unless the Zero '
                             'Depreciation add-on applies, depreciation is deducted from the cost of replacement parts: '
                             'rubber, nylon and plastic parts 50%; fibreglass parts 30%; glass parts nil; metal parts '
                             'by vehicle age - up to 6 months nil, 6 months to 1 year 5%, 1 to 2 years 10%, 2 to 3 years '
                             '15%, 3 to 4 years 25%.'),
            ('Zero Depreciation under MTR-DEMO-001', 'Zero Depreciation is purchased, so depreciation is not deducted '
                                                     'for eligible partial-loss repairs, for a maximum of two eligible '
                                                     'claims per policy year. From the third partial-loss claim in the '
                                                     'same policy year, the depreciation rates above apply.'),
            ('Total loss and theft', 'The maximum amount payable is the IDV less the applicable deductibles, subject to '
                                     'the policy terms and authorized human review. Zero Depreciation does not apply to '
                                     'theft or total loss.'),
        ]),
        ('Section 2 - Third-party liability and Section 3 - Personal accident', [
            ('Section 2 - Third-party liability', 'Third-party liability is included subject to applicable law and '
                                                  'policy terms. It covers legal liability for death of or bodily '
                                                  'injury to third parties and damage to third-party property arising '
                                                  'from the use of the insured vehicle. No specific liability limit is '
                                                  'provided in this fictional document. Deductibles do not apply to '
                                                  'third-party liability claims.'),
            ('Section 3 - Personal accident (owner-driver)', 'Personal accident cover for the owner-driver is included '
                                                             'with a capital sum insured of INR 1,500,000 for accidental '
                                                             'death or permanent total disablement while driving, '
                                                             'mounting or dismounting the insured vehicle. The '
                                                             'owner-driver must hold a valid driving licence at the time '
                                                             'of the accident.'),
        ]),
        ('General exclusions', [
            ('We will not pay for', '(a) normal wear and tear and gradual deterioration; (b) mechanical or electrical '
                                    'breakdown without an insured event; (c) damage while the vehicle is driven under '
                                    'the influence of alcohol or drugs; (d) commercial use, including hire or reward, '
                                    'ride-hailing and delivery services; (e) any loss while the vehicle is driven by a '
                                    'person without a valid driving licence; (f) consequential loss, such as loss of '
                                    'use or the cost of a rental vehicle; (g) loss caused by war, invasion or nuclear '
                                    'risks; (h) damage to tyres and tubes unless the vehicle is damaged at the same '
                                    'time in the same insured event.'),
            ('Further damage', 'The insured must take reasonable steps to prevent further damage. Additional damage '
                               'caused by continuing to drive or operate a damaged vehicle is not covered.'),
        ]),
        ('Flood, water and engine damage', [
            ('Direct flood damage', 'Direct flood damage is covered under own damage (Section 1).'),
            ('Restarting a waterlogged engine', 'Consequential engine damage from restarting a waterlogged engine is '
                                                'excluded. This includes hydrostatic lock and internal engine damage '
                                                'caused by attempting to start or crank the engine after water has '
                                                'entered it.'),
            ('Engine Protection', 'Engine protection is not included under MTR-DEMO-001. The Engine Protection add-on '
                                  'described in the Motor Add-on Covers brochure was not purchased.'),
            ('What to do', 'If the vehicle is waterlogged, do not attempt to start the engine. Arrange towing to the '
                           'nearest garage; reasonable towing charges are reimbursed up to INR 1,500 per claim under '
                           'Section 1.'),
        ]),
        ('General conditions', [
            ('1. Driving licence', 'The driver must hold a valid driving licence.'),
            ('2. Notification', 'Notify us as soon as possible and within 48 hours of discovering an accident or theft. '
                                'Late notification requires human review and may affect the claim.'),
            ('3. Repairs', 'Obtain our authorization before non-emergency repairs. Emergency repairs needed to prevent '
                           'further damage may be carried out without prior authorization; keep the invoices.'),
            ('4. Cooperation', 'Cooperate with our authorized surveyor or investigator and provide the documents listed '
                               'in the Motor Claims Procedure.'),
            ('5. Fraud', 'If a claim is fraudulent in any respect, it will not be paid.'),
            ('6. Reasonable care', 'The insured must take reasonable steps to safeguard the vehicle and prevent further '
                                   'damage.'),
        ]),
        ('Claims settlement and document precedence', [
            ('Settlement', 'Claims are assessed under the Motor Claims Procedure. Cashless repairs are subject to '
                           'network garage availability and our authorization. Reimbursement requires final repair '
                           'invoices and payment receipts.'),
            ('Precedence', 'The Motor Policy Schedule prevails for policy-specific details (IDV, deductibles, NCB and '
                           'add-ons purchased). This Wording prevails for cover, exclusions and conditions. The Motor '
                           'Insurance FAQ gives general explanations only and does not change the cover.'),
            ('Claim decisions', 'No claim is approved or denied by these documents. Claim decisions are made by '
                                'authorized human claims staff. This wording is synthetic portfolio data and not '
                                'insurance advice.'),
        ]),
    ]),
    ('motor_addon_covers.pdf', 'Motor Add-on Covers', [
        ('About add-on covers', [
            ('What add-ons are', 'Add-on covers are optional extensions that can be bought with a Private Car Package '
                                 'Policy for an additional premium. This brochure describes the add-ons offered by '
                                 'Sample Insurer (Fictional).'),
            ('Purchase status', 'An add-on applies only if the Motor Policy Schedule shows it as purchased. For policy '
                                'MTR-DEMO-001 the purchased add-ons are Zero Depreciation and Consumables Cover. Engine '
                                'Protection, Roadside Assistance, Return to Invoice and Key Replacement were not '
                                'purchased.'),
            ('Precedence', 'Where this brochure differs from the Schedule or the Policy Wording, the Schedule and the '
                           'Policy Wording prevail.'),
        ]),
        ('Zero Depreciation (purchased for MTR-DEMO-001)', [
            ('What it covers', 'The depreciation that would otherwise be deducted from the cost of replacement parts in '
                               'an eligible partial-loss repair.'),
            ('Limit for MTR-DEMO-001', 'Maximum two eligible claims per policy year. From the third claim in the same '
                                       'policy year, standard depreciation applies.'),
            ('Not covered', 'Theft or total loss claims (Zero Depreciation does not apply to theft or total loss); tyres '
                            'and tubes unless damaged in the same insured event; parts affected by wear and tear or '
                            'mechanical breakdown.'),
            ('Deductibles', 'Zero Depreciation does not remove the compulsory or voluntary deductible.'),
        ]),
        ('Engine Protection and Return to Invoice (not purchased for MTR-DEMO-001)', [
            ('Engine Protection - general description', 'Engine Protection typically covers engine damage caused by '
                                                        'water ingression or leakage of lubricating oil, including '
                                                        'damage from attempting to start a waterlogged engine, '
                                                        'depending on the terms of the policy that includes it.'),
            ('Engine Protection - status', 'Not purchased for MTR-DEMO-001. Consequential engine damage from restarting '
                                           'a waterlogged engine is therefore excluded under the Motor Policy Wording.'),
            ('Return to Invoice', 'Generally pays the difference between the IDV and the original invoice price of the '
                                  'vehicle after a total loss or theft. Not purchased for MTR-DEMO-001, so a total loss '
                                  'or theft claim is limited to the IDV.'),
        ]),
        ('Roadside Assistance and Key Replacement (not purchased for MTR-DEMO-001)', [
            ('Roadside Assistance', 'Generally provides 24-hour help such as towing up to 50 km, battery jump-start, '
                                    'flat tyre change and fuel delivery. Not purchased for MTR-DEMO-001. The only '
                                    'towing benefit is reimbursement of reasonable towing to the nearest garage up to '
                                    'INR 1,500 per claim under own damage after an insured event.'),
            ('Key Replacement', 'Generally pays for replacing lost or stolen vehicle keys and locks. Not purchased for '
                                'MTR-DEMO-001.'),
        ]),
        ('Consumables Cover (purchased for MTR-DEMO-001) and summary', [
            ('What it covers', 'Consumables such as engine oil, coolant, brake fluid, nuts, bolts and clips used during '
                               'an admissible own-damage repair.'),
            ('Condition', 'Consumables Cover is payable only when the related own-damage claim is admissible. It does '
                          'not apply to routine servicing or to repairs after mechanical breakdown without an insured '
                          'event.'),
            ('Summary for MTR-DEMO-001', 'Zero Depreciation - purchased. Consumables Cover - purchased. Engine '
                                         'Protection - not purchased. Roadside Assistance - not purchased. Return to '
                                         'Invoice - not purchased. Key Replacement - not purchased.'),
        ]),
    ]),
    ('motor_claims_procedure.pdf', 'Motor Claims Procedure', [
        ('Reporting a claim', [
            ('When to notify', 'Notify Sample Insurer (Fictional) as soon as possible and within 48 hours of discovering '
                               'an accident or theft. Delays require human review.'),
            ('How to notify', 'Use the fictional claims portal claims.example.invalid or the fictional helpline '
                              'DEMO-HELPLINE. Quote policy number MTR-DEMO-001 and vehicle registration DEMO-REG-0001.'),
            ('Claim reference', 'You will receive a claim reference number. Keep it for all communication.'),
            ('Prevent further damage', 'Take reasonable steps to prevent further damage, for example by moving the '
                                       'vehicle to a safe place, and do not start a waterlogged engine.'),
        ]),
        ('Accident claim documents', [
            ('Documents', 'Submit a completed claim form, the policy details, the vehicle registration certificate '
                          '(RC), the driving licence of the driver at the time of the accident, a repair estimate and '
                          'photographs of the damage.'),
            ('Police report', 'A police report is required where applicable, for example when a third party is injured '
                              'or killed, when third-party property is damaged, or in a hit-and-run.'),
            ('Third-party claims', 'Also send any legal notice or court papers received. Do not admit liability or '
                                   'negotiate a settlement yourself.'),
        ]),
        ('Theft claim documents', [
            ('Report the theft', 'Report the theft to the police and obtain a First Information Report (FIR). Notify us '
                                 'as soon as possible and within 48 hours of discovering the theft.'),
            ('Documents', 'Submit the claim form, the policy details, the RC, the police FIR and all available vehicle '
                          'keys. A police final report stating that the vehicle has not been traced is required before '
                          'a theft claim is settled.'),
            ('Investigation and settlement', 'Cooperate with the authorized investigator. Theft claims are settled on '
                                             'the basis of the IDV less applicable deductibles, subject to policy terms '
                                             'and authorized human review. Zero Depreciation does not apply to theft.'),
        ]),
        ('Repairs, surveys and payment', [
            ('Authorization and survey', 'Obtain our authorization before non-emergency repairs. A surveyor inspection '
                                         'is required before repairs when the repair estimate exceeds INR 50,000.'),
            ('Cashless repair', 'Available at network garages, subject to network garage availability and our '
                                'authorization. You pay the deductibles and any amounts not covered directly to the '
                                'garage.'),
            ('Reimbursement', 'If you use a non-network garage, pay the garage and submit the final repair invoices and '
                              'payment receipts.'),
            ('Towing', 'Towing receipts are needed to claim the towing reimbursement of up to INR 1,500 per claim.'),
        ]),
        ('Flood claims and claim decisions', [
            ('Flood or waterlogging', 'Do not attempt to start the engine. Photograph the water level, arrange towing to '
                                      'the nearest garage and notify us within 48 hours of discovery.'),
            ('Assessment', 'Direct flood damage is assessed under own damage. Consequential engine damage from '
                           'restarting a waterlogged engine is excluded because Engine Protection was not purchased.'),
            ('Claim decisions', 'Claim decisions are made by authorized human claims staff. We aim to communicate a '
                                'decision within 15 working days of receiving all required documents. This timeline is '
                                'a service target, not a guarantee.'),
            ('Synthetic data', 'This procedure is synthetic portfolio data and not insurance advice.'),
        ]),
    ]),
    ('motor_insurance_faq.pdf', 'Motor Insurance FAQ', [
        ('About this FAQ and general terms', [
            ('General information only', 'This FAQ gives general explanations of motor insurance terms. It is not '
                                         'policy-specific. Policy-specific terms for MTR-DEMO-001 are in the Motor '
                                         'Policy Schedule and the Motor Policy Wording, which prevail over this FAQ.'),
            ('What is IDV?', 'In general, the insured declared value is the insurer\'s agreed value of the vehicle and '
                             'the maximum amount payable for a total loss or theft. For MTR-DEMO-001 the IDV is shown in '
                             'the Schedule.'),
            ('What is a No Claim Bonus (NCB)?', 'In general, NCB is a discount on the own-damage premium for claim-free '
                                                'years; across the market it commonly ranges from 20% to 50%. The NCB '
                                                'that applies to MTR-DEMO-001 is shown in the Schedule.'),
            ('What is a deductible?', 'In general, a deductible is the part of each own-damage claim that you bear '
                                      'yourself.'),
        ]),
        ('Coverage questions (general)', [
            ('Is flood damage usually covered?', 'Many package policies cover direct flood damage. Engine damage caused '
                                                 'by restarting a waterlogged engine is often excluded unless an engine '
                                                 'protection add-on is bought. For MTR-DEMO-001, Engine Protection was '
                                                 'not purchased.'),
            ('Is roadside assistance part of every policy?', 'No. Roadside assistance is generally an optional add-on. '
                                                             'It was not purchased for MTR-DEMO-001.'),
            ('Does insurance cover servicing or wear and tear?', 'Routine servicing, normal wear and tear and mechanical '
                                                                 'breakdown without an insured event are generally not '
                                                                 'covered.'),
            ('Can I use my private car for ride-hailing?', 'Private car policies generally exclude commercial use. '
                                                           'MTR-DEMO-001 permits private use only.'),
        ]),
        ('Claims questions (general)', [
            ('How soon should I report a claim?', 'In general, report as soon as possible. Some policies in the market '
                                                  'allow longer reporting periods, but MTR-DEMO-001 requires '
                                                  'notification within 48 hours of discovering an accident or theft.'),
            ('Can I choose any garage?', 'You can use a network garage for cashless repair, subject to availability and '
                                         'authorization, or a non-network garage and claim reimbursement with final '
                                         'invoices and payment receipts.'),
            ('Will a claim affect my NCB?', 'In general, an own-damage claim can reduce or remove the NCB at renewal. '
                                            'Renewal terms are not part of these synthetic documents.'),
            ('How long does a claim decision take?', 'The Motor Claims Procedure sets a service target; see that '
                                                     'document.'),
        ]),
        ('Important notice', [
            ('General vs policy-specific', 'General answers in this FAQ describe common market practice and may differ '
                                           'from MTR-DEMO-001. Where they differ, the Motor Policy Schedule and the '
                                           'Motor Policy Wording prevail.'),
            ('No claim decisions', 'This FAQ cannot approve or deny any claim. All documents in this collection are '
                                   'synthetic portfolio data, use fictional people, vehicles and policy numbers, and '
                                   'are not insurance or legal advice.'),
        ]),
    ]),
]

PAGE_W, PAGE_H, MARGIN = 595, 842, 56


def _write(page, y, text, size, font, color=(0.09, 0.17, 0.23)):
    rect = pymupdf.Rect(MARGIN, y, PAGE_W - MARGIN, PAGE_H - 70)
    unused = page.insert_textbox(rect, text, fontsize=size, fontname=font, color=color)
    if unused < 0:
        raise ValueError(f'Text overflows page: {text[:60]}...')
    return y + (rect.height - unused) + 4


def build_pdf(file_name, title, pages):
    doc = pymupdf.open()
    for number, (heading, blocks) in enumerate(pages, 1):
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        page.insert_text((MARGIN, 32), HEADER, fontsize=7.5, fontname='helv', color=(0.55, 0.1, 0.1))
        y = _write(page, 48, f'{title} - {POLICY} (fictional)', 15, 'hebo')
        y = _write(page, y + 4, heading, 12.5, 'hebo')
        for sub, text in blocks:
            if sub:
                y = _write(page, y + 6, sub, 10.5, 'hebo')
            y = _write(page, y, text, 10, 'helv')
        page.insert_text((MARGIN, PAGE_H - 40), f'{title} | Policy {POLICY} (fictional) | Page {number} of {len(pages)}',
                         fontsize=8, fontname='helv')
        page.insert_text((MARGIN, PAGE_H - 28), 'SYNTHETIC - fictional data - not insurance advice',
                         fontsize=8, fontname='helv')
    doc.set_metadata({'title': f'{title} (synthetic)', 'author': 'InsureAI Motor Copilot synthetic data generator',
                      'subject': 'Synthetic motor insurance document - fictional - not insurance advice',
                      'keywords': f'synthetic, fictional, {POLICY}', 'creator': 'scripts/build_knowledge_base.py',
                      'producer': 'PyMuPDF', 'creationDate': FIXED_DATE, 'modDate': FIXED_DATE})
    path = OUT / file_name
    doc.save(path, garbage=4, deflate=True, no_new_id=True)
    doc.close()
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    inventory = []
    for file_name, title, pages in DOCUMENTS:
        path = build_pdf(file_name, title, pages)
        inventory.append({'file': file_name, 'title': title, 'pages': len(pages),
                          'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        print(f'{file_name}: {len(pages)} pages')
    manifest = {'description': 'Synthetic motor insurance knowledge base (Phase 2.3). Fictional data; not insurance '
                               'advice. Built by scripts/build_knowledge_base.py; data/synthetic_motor_policy.pdf is '
                               'unchanged and separate.',
                'policy_number': POLICY, 'documents': inventory,
                'total_pages': sum(d['pages'] for d in inventory)}
    (OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('total pages:', manifest['total_pages'])


if __name__ == '__main__':
    main()
