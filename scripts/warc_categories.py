"""Keyword rules that turn the three open-ended WARC answers into categories (multi-label).
Each rule is a regular expression applied to the lower-cased text; one answer can match several categories.
An answer that matches nothing is counted as 'Other / unclear'."""
import re
import pandas as pd

# ───────────── Q2: main reason for the student's challenges ─────────────
CHALLENGE = {
    "Understanding assignment/prompt": r"misunderst|not understand|did ?n[o']t understand|incomprehen|(under|mis)?stand\w* (of )?(the )?(assignment|prompt|task|instruction|requirement|question|objective|guideline)|instruction|prompt|requirement|objectives?\b|guideline|rubric|professor'?s? (comment|expectation|feedback|wish)|assignment (was )?(unclear|confus)|ignor\w* (the )?(assignment|guideline|prompt)",
    "Thesis statement": r"thesis",
    "Essay structure/organization": r"structur|outlin|organi[sz]|paragraph|introduction|conclusion|transition|\bflow|coheren|order of|alignment",
    "Brainstorming/ideas": r"brainstorm|brainstrom|\bideas?\b|idea generation|topic (selection|choice)|choos\w* (a |the )?topic|find\w* (a |the )?topic|what to write|creativ|originality|narrow\w* (down )?(a |the )?topic|come up with|coming up with",
    "Argumentation/analysis": r"argument|analy[sz]|critical thinking|reasoning|counter ?argument|\blogic|\bclaims?\b|depth|insight|interpret|elaborat|opinion|\bstance|\bposition\b|perspective|opposing|descri\w+ instead|summari[sz]|retell|\bdescriptive",
    "Evidence/sources/citations": r"evidence|\bsources?\b|citation|\bcite|referenc|\bquot|research (skills?|methods?|questions?)|doing research|find\w* (the )?(sources|literature)|plagiar|paraphras|\bexamples?\b|support(ing)? (the |their )?(claim|argument|point)|resources",
    "Reading comprehension": r"reading comprehension|(understand|analy[sz]|interpret|familiar|read)\w* (with )?(the |a |this )?(text|article|reading|book|novel|story|poem|source|author)|did ?n[o']t (read|finish reading) (the |this |her |his )?(text|article|reading|readings|book|novel|story|poem|source|material)|\breadings?\b|reading (skills|habit)|(poor|lack of|limited|weak) (reading|text)|retell|connection with the (text|reading)",
    "English proficiency/grammar": r"english|language|grammar|vocabular|proficien|spelling|punctuat|non-native|\besl\b|word choice|sentence (structure|construction)|mechanics",
    "Lack of experience/skills": r"experience|inexperienc|unfamiliar|not familiar|lack\w* (of )?(prior |background |basic )?(practice|skills?|knowledge|background|training)|new to|\bskills?\b|academic writing|\bpractice|\bnovice|for the first time|first[- ]time|never (written|wrote|done|did)|not knowing how|how to write|did ?n[o']t know how",
    "Time management/planning": r"(lack of|not enough|little|limited|spend|spent|spending|managing|short|tight|running out of|poor|enough) time|lack\w* (of )?(the )?time|\bno time\b|time[- ]management|deadline|procrastinat|\brush|last[- ]minute|\bplanning\b|schedul|\bplan\b|time constraint|time pressure|workload",
    "Clarity/wording": r"clarity|unclear|\bclear(ly)? (express|state|convey|articul|formulat|writ|languag)|wording|\bphras|rephras|express|articulat|\bvague|wordy|concis|precis|convey|formulat|repetit|redundan|sentence (clarity|variety)|unpack|\bchaotic|messy",
    "Lack of preparation/independent work": r"prepar|independen|\beffort|did ?n[o']t (do|bring|write|prepare|read|complete|finish|start)|no draft|not writing drafts|without (a )?draft|came without|\bpassiv|depend(ent|ing|s)? on|rely on|expect\w* (me|the tutor)|(hasn'?t|has not|had not|not) (yet )?(started|written)|careless|\blaz|ignor",
    "Emotional/motivation": r"motivat|confiden|anxi|stress|nervous|\bfear|afraid|scared|overthink|pressure|\bworr|self-esteem|overwhelm|burnout|\bmental(ly)?\b|tired|fatigue|\bshy|insecur|doubt|(lack of|loss of|no|not) interest|uninterest|discourag|frustrat|hesitat|sleep|health (issue|problem)",
    "AI use": r"\bai\b|chat ?gpt|\bgpt|artificial intelligence|generative|copilot|grammarly",
    "No significant challenge": r"\bno (visible |major |significant |serious |real |particular |specific |big |special |certain |unsolvable )*(challenge|problem|issue|difficult|struggle)|(did ?n[o']t|does ?n[o']t|do ?n[o']t) (really |seem to |appear to )*(have|face|had|struggle|experience)( any| certain| particular)?( major| significant| serious| real| specific| visible)* ?(challenge|problem|difficult|issue|struggle)|n/a|\bnone\b|not applicable|everything (was|is) (fine|good|great)|doing (great|well)|brilliant|\bbright\b|nothing (specific|major|serious)|not struggling|did ?n[o']t struggle",
}

# ───────────── Q1: activities in the session ─────────────
ACTIVITY = {
    "Set the agenda / built rapport": r"agenda|icebreak|small talk|rapport|friendly|greet|introduc\w* (myself|ourselves)|get(ting)? to know|warm[- ]up|expectation|goals? (of|for) the session",
    "Discussed the assignment/prompt": r"prompt|assignment|instruction|requirement|rubric|objective|guideline|criteria",
    "Brainstorming / idea generation": r"brainstorm|brainstrom|generat\w* ideas|\bideas?\b|mind map|free ?writ|clustering|choos\w* (a |the )?topic|topic (selection|choice)",
    "Thesis statement": r"thesis",
    "Outlining / essay structure": r"outlin|structur|organi[sz]|paragraph|introduction|conclusion|transition|\bflow|coheren|topic sentence",
    "Argumentation / analysis": r"argument|analy[sz]|counter ?argument|reasoning|critical|\blogic|\bclaims?\b",
    "Evidence / sources / citations": r"evidence|\bsources?\b|citation|\bcite|referenc|\bquot|research|plagiar|paraphras|bibliograph|\bapa\b|\bmla\b|chicago",
    "Reviewed / read the draft": r"draft|reread|re-read|read (it |the |her |his |their )?(essay|paper|text|work|aloud|out loud)|out loud|aloud|reviewed|went through|looked (at|through|over)|read through",
    "Grammar / language / formatting": r"grammar|vocabular|language|spelling|punctuat|word choice|sentence (structure|construction|level|variety)|mechanics|\bformat|wording|\bphras|rephras|proofread|typo|polish",
    "Gave feedback / revision plan": r"feedback|comment|revis|improv|suggest|recommend|correct|rewrote|rewrit|rewor|redraft|\bedit",
    "Explained concepts / examples": r"explain|example|demonstrat|\bmodel|template|sample|clarif|taught|showed|walked|\bguid(ed|ing|e)\b|exercise|practic|activity|worksheet|handout",
    "Discussed readings / texts": r"readings? (of|from|assign)|assigned reading|course reading|the readings|(discussed|analy[sz]ed|read|reviewed|went through|talked about) (the )?(text|article|book|novel|story|poem|reading)|\btexts\b|\bnovel\b|\bpoem\b|\barticle\b",
    "Planned next steps": r"next steps?|follow[- ]up|homework|to[- ]do|next session|next time|another session|come back|schedul\w* (a |the )?(next|another|follow)|plan\w* (for|the) (next|future|revision)|future (steps|work|sessions)|agreed (to|on)",
}

# ───────────── Q3: suggested next steps ─────────────
NEXTSTEP = {
    "Practice / keep writing": r"\bpractic|keep (writing|working)|write more|more writing|continue (to )?(write|practic|work)|regular(ly)? writ|\bdrills?\b|\bexercis|habit",
    "Come back to WARC / more sessions": r"\bwarc\b|writing (and academic )?(resource )?cent|more sessions?|another session|come back|visit(ing)? (the )?(center|centre|tutor)|follow[- ]up|next session|\bsessions?\b|\btutor(ing|s)?\b|\bfellow",
    "Meet the professor / office hours": r"professor|\bprof\b|office hours|instructor|teacher|\bfaculty|lecturer",
    "Revise structure / outline": r"outlin|structur|organi[sz]|paragraph|introduction|conclusion|transition|topic sentence",
    "Work on thesis / argument": r"thesis|argument|analy[sz]|counter ?argument|reasoning|\bclaims?\b|\blogic",
    "Brainstorm / develop ideas": r"brainstorm|\bideas?\b|\btopics?\b|mind map|free ?writ",
    "Study the prompt / requirements": r"prompt|assignment|instruction|requirement|rubric|guideline|criteria",
    "Add evidence / cite sources": r"evidence|\bsources?\b|citation|\bcite|referenc|\bquot|research|bibliograph|paraphras|\bexamples?\b",
    "Read more / reread the text": r"\bread\b|reread|re-read|reading|\btext\b|article|book|novel|literature|summar",
    "Language: grammar / vocabulary / clarity": r"grammar|vocabular|language|english|spelling|punctuat|word choice|sentence|wording|\bphras|rephras|clarity|\bclear(ly)?\b|proofread|format",
    "Plan time / start early": r"(more|enough|spend|spent|manage|managing|allocate|allow|ahead of|extra) time|time[- ]management|\bearly\b|earlier|\bsooner|deadline|procrastinat|schedul|\bplan(ning)?\b|in advance|manage",
    "Revise / get feedback": r"feedback|comment|revis|rewrit|redraft|rewor|\bedit|improv|correct|\bfix",
    "Nothing needed / already addressed": r"\baddressed\b|for now (it'?s |she is |he is |she'?s |he'?s )?(good|fine)|did ?n[o']t have any (major )?challenges|no challenges|\bsolved|was addressed|were addressed|been addressed|already (addressed|resolved|covered)|(challenges?|it|they) (was|were|is|are) (addressed|resolved|solved)|nothing|n/a|\bnone\b|no (need|further|more)|not (needed|necessary|required)|resolved|solved",
}

PLACEHOLDER = {"-", "--", "---", ".", "..", "...", "?", "x", "/", "n/a", "na", "null", "test", "tests", "testing", ""}


def clean_text(s):
    if s is None or s != s:
        return None
    s = re.sub(r"\s+", " ", str(s).replace("\u2019", "'")).strip()
    return None if s.lower() in PLACEHOLDER or len(s) <= 1 else s


def categorise(series, rules, exclusive=("No significant challenge", "Nothing needed / already addressed")):
    """0/1 DataFrame, one column per category. Empty answers -> all zeros.
    'Exclusive' categories only count when no other category matched (so 'no challenge' is not mixed with real ones)."""
    low = series.fillna("").str.lower()
    out = pd.DataFrame({k: low.str.contains(rx, regex=True).astype(int) for k, rx in rules.items()}, index=series.index)
    out.loc[series.isna(), :] = 0
    for k in exclusive:
        if k in out:
            others = out.drop(columns=[k]).sum(axis=1)
            out.loc[others > 0, k] = 0
    out["Other / unclear"] = ((out.sum(axis=1) == 0) & series.notna()).astype(int)
    return out
