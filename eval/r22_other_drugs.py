"""Round 22, part A, extra check: real drugs that are NOT in the lexicon, said correctly. At each threshold, how many are recorded as another drug?

    python -m eval.r22_other_drugs

The scene sets hold only one such drug (tramadol). The names below are generic names written down from general knowledge before the first run
of this file (hospital, ambulance and home medicines in India); no frequency data. Typed text, so this is the match alone, without the recogniser."""
from __future__ import annotations

from datetime import datetime

from eval.r22_threshold import NOW, VALUES
from jatayu import config
from jatayu.extract.rules import RulesExtractor
from jatayu.lexicon import Lexicon

NAMES = """tramadol pethidine buprenorphine pentazocine nalbuphine codeine oxycodone hydromorphone methadone remifentanil sufentanil alfentanil
propofol etomidate thiopental dexmedetomidine rocuronium vecuronium atracurium suxamethonium succinylcholine neostigmine glycopyrrolate
haloperidol olanzapine risperidone quetiapine chlorpromazine promethazine prochlorperazine metoclopramide domperidone granisetron palonosetron
phenytoin fosphenytoin levetiracetam valproate phenobarbital carbamazepine clonazepam alprazolam nitrazepam clobazam temazepam
dopamine dobutamine noradrenaline vasopressin phenylephrine ephedrine milrinone isoprenaline digoxin verapamil diltiazem metoprolol esmolol
propranolol atenolol bisoprolol carvedilol labetalol hydralazine nifedipine amlodipine enalapril ramipril lisinopril losartan telmisartan
lidocaine lignocaine bupivacaine procainamide flecainide sotalol clopidogrel ticagrelor prasugrel heparin enoxaparin warfarin rivaroxaban apixaban
dabigatran alteplase tenecteplase streptokinase reteplase atorvastatin rosuvastatin simvastatin insulin metformin glimepiride gliclazide sitagliptin
dexamethasone prednisolone prednisone methylprednisolone betamethasone budesonide beclometasone fluticasone formoterol salmeterol terbutaline
theophylline aminophylline doxofylline montelukast chlorphenamine chlorpheniramine cetirizine levocetirizine fexofenadine loratadine hydroxyzine
ranitidine famotidine pantoprazole omeprazole rabeprazole esomeprazole ceftriaxone cefotaxime cefixime cefuroxime cefazolin amoxicillin ampicillin
piperacillin meropenem imipenem gentamicin amikacin azithromycin clarithromycin doxycycline ciprofloxacin levofloxacin metronidazole vancomycin linezolid
artesunate quinine chloroquine hydroxychloroquine ivermectin albendazole aciclovir oseltamivir fluconazole diclofenac ibuprofen naproxen ketoprofen
indomethacin aceclofenac etoricoxib mefenamic nimesulide mannitol spironolactone torasemide torsemide bumetanide acetazolamide hydrochlorothiazide
oxytocin misoprostol methylergometrine carboprost pralidoxime flumazenil physostigmine activated hydroxocobalamin acetylcysteine baclofen tizanidine
gabapentin pregabalin amitriptyline nortriptyline escitalopram sertraline fluoxetine mirtazapine lithium donepezil levodopa octreotide somatostatin""".split()
T0 = datetime(2026, 12, 7, 10, 0).astimezone()


def main() -> int:
    lex = Lexicon.load()
    x = RulesExtractor(lex)
    names = [n for n in dict.fromkeys(NAMES) if lex.lookup_drug(n) is None]
    print(f"{len(names)} real drug names that are not in the lexicon ({len(set(NAMES)) - len(names)} of the list are in it and were left out)\n")
    hits = []
    for n in names:
        for e in x.extract(f"Gave {n} 10 mg IV.", T0):
            d = getattr(e, "drug", None)
            if d is not None and lex.has_drug(d.value):
                sim = round(100 * x._spelling("".join((d.raw or "").split()), d.value), 1)
                hits.append((sim, n, d.value, d.raw, sorted(f.code for f in e.flags if f.severity == "high")))
    rows = sorted({*VALUES, 81, 83, 85, 87, 90, 94, 98})
    print("| Threshold | Recorded as another drug | with no warning |\n|---|---|---|")
    for t in rows:
        k = [h for h in hits if h[0] >= t]
        print(f"| {t}{' (now)' if t == NOW else ''} | {len(k)} of {len(names)} | {sum(not h[4] for h in k)} |")
    print("\n| Similarity | Said | Recorded as | High flags |\n|---|---|---|---|")
    for h in sorted(hits, reverse=True):
        print(f"| {h[0]} | {h[1]} | {h[2]} | {', '.join(h[4]) or 'none'} |")
    return 0


if __name__ == "__main__":
    out = config.ROOT / "results" / "r22" / "threshold"
    out.mkdir(parents=True, exist_ok=True)
    raise SystemExit(main())
