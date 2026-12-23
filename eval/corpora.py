"""Load the evaluation corpora from data/external as records with text and metadata.

Sources are fetched by eval/fetch_data.py, and the Liang et al. repository by a git clone at the
commit named in docs/evaluation/plan.md §8. Record fields follow the manifest of plan §1.
`group_key` names the unit that must stay inside one split: the prompt for essays and for
generated text, the document for everything else.

`flags` records what limits the use of a text:

* "pilot": its scores and labels were seen in the pilots, so it may only be in calib.
* "source_in_scorer_training": it comes from RAID, on which the GPTTrace scorer was trained, so it
  is no evidence about unseen human text.
* "attacked": AI text that was paraphrased or rewritten to hide its origin (plan §2, M4). It stays out
  of the AI error rates and is reported on its own.
* "seen_before_freeze": its scores were looked at before eval_plan_v2 was tagged, so it may only be
  in calib.

The corpora added for eval_plan_v2 (plan §10) also carry `variant`, the way a text was produced, and,
for essays written on an ELLIPSE prompt, `topic`, the name of that prompt.
"""

import csv
import io
import json
import re
import sqlite3
import zipfile
from pathlib import Path

ELLIPSE_TEST_PASSWORD = b"ellipse_test"  # published in the corpus README
from essay_tasks import TOPICS as ELLIPSE_TOPICS  # noqa: E402  the 44 ELLIPSE prompt names

# (folder, label, author group, domain, generator)
LIANG_GROUPS = [
    ("Human_Data/TOEFL_real_91", "human", "nonnative", "student_essay", None),
    ("Human_Data/HewlettStudentEssay_real_88", "human", "native", "student_essay", None),
    ("Human_Data/CollegeEssay_real_70", "human", "native", "student_essay", None),
    ("Human_Data/CS224N_real_145", "human", "unknown", "academic", None),
    ("Human_Data/TOEFL_gpt4polished_91", "ai_edited", "nonnative", "student_essay", "gpt-4 (polish)"),
    ("Human_Data/HewlettStudentEssay_GPTsimplify_88", "ai_edited", "native", "student_essay", "chatgpt (simplify)"),
    ("GPT_Data/CollegeEssay_gpt3_31", "ai", None, "student_essay", "gpt-3"),
    ("GPT_Data/CollegeEssay_gpt3PromptEng_31", "ai", None, "student_essay", "gpt-3 (prompt engineered)"),
    ("GPT_Data/CS224N_gpt3_145", "ai", None, "academic", "gpt-3"),
    ("GPT_Data/CS224N_gpt3PromptEng_145", "ai", None, "academic", "gpt-3 (prompt engineered)"),
]


def _record(text, source, source_id, label, author_group, domain, generator, group_key, license, date_written,
            flags=(), **extra):
    return {"text": text, "source": source, "source_id": str(source_id), "label": label,
            "author_group": author_group, "domain": domain, "generator": generator,
            "group_key": f"{source}/{group_key}", "license": license, "date_written": date_written,
            "flags": list(flags), **extra}


def _jsonl(path: Path) -> list[dict]:
    # Split on the newline only: str.splitlines also breaks at separators such as U+2028, which occur
    # inside the texts.
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]


def ellipse(root: Path) -> list[dict]:
    csv.field_size_limit(10 ** 9)
    with (root / "ELLIPSE_Final_github_train.csv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    with zipfile.ZipFile(root / "ELLIPSE_Final_github_test.zip") as archive:
        data = archive.read("ELLIPSE_Final_github_test.csv", pwd=ELLIPSE_TEST_PASSWORD)
    rows += list(csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")))
    # The date is an upper bound from the public release of these essays, not a date of writing.
    return [_record(r["full_text"], "ellipse", r["text_id_kaggle"], "human", "nonnative", "student_essay", None,
                    f"prompt/{r['prompt']}", "CC BY 4.0", "2022-08 or earlier") for r in rows]


def textsight(root: Path) -> list[dict]:
    data = root / "data"
    out = []
    for r in _jsonl(data / "human_literature_publicdomain.jsonl"):
        out.append(_record(r["text"], "textsight", r["id"], "human", "unknown", "literature", None,
                           f"work/{r['attribution']}", "public domain", "before 1940"))
    for r in _jsonl(data / "human_pmc_ccby_nonanglophone.jsonl"):
        # Nonnative is inferred by the dataset from the country of the authors' affiliation.
        out.append(_record(r["text"], "textsight", r["id"], "human", "nonnative", "academic", None,
                           f"pmc/{r['pmc_id']}", r["licence"], r["publication_year"]))
    for r in _jsonl(data / "human_wikipedia_pre2022.jsonl"):
        out.append(_record(r["text"], "textsight", r["id"], "human", "unknown", "encyclopedic", None,
                           f"article/{r['id'].rsplit('-', 1)[0]}", r["licence"], "before 2022"))
    for r in _jsonl(data / "ai_generated_2026-09-29.jsonl"):
        out.append(_record(r["text"], "textsight", r["id"], "ai", None, r["genre"], r["source"],
                           f"topic/{r['topic']}", "CC BY SA 4.0", r["generated"]))
    return out


def meld(root: Path) -> list[dict]:
    out = []
    for r in _jsonl(root / "meld_sample.jsonl"):
        human = r["label"] == 0
        out.append(_record(
            r["text"], "meld", r["id"], "human" if human else "ai", "unknown" if human else None, r["domain"],
            None if human else r["generator"], r["prompt_id"], "terms of the original source",
            "not stated (earlier public corpora, notably RAID)" if human else "2026",
            flags=("source_in_scorer_training",) if human else ()))
    return out


def liang(root: Path) -> list[dict]:
    out = []
    for folder, label, author_group, domain, generator in LIANG_GROUPS:
        name = Path(folder).name
        docs = json.loads((root / "Data_and_Results" / folder / "data.json").read_text(encoding="utf-8"))
        for i, d in enumerate(docs):
            out.append(_record(d["document"], "liang", f"{name}/{i}", label, author_group, domain, generator,
                               f"{name}/{i}", "none stated", "2023 or earlier", flags=("pilot",)))
    return out


GEDE_LICENSE = "CC BY-NC-SA 4.0"
GEDE_DATASETS = {1: "argument-annotated-essays", 3: "BAWE"}  # 2 is PERSUADE, left out (plan §9)
GEDE_PLAIN = {"task", "task+summary", "summary", "task+resource"}
GEDE_EDITED = {"improve-human", "rewrite-human"}


def gede(root: Path) -> list[dict]:
    """GEDE (Gehring et al.): BAWE university essays and essays from an online forum, with AI essays.

    The human essays of the forum set are not in the database, so only BAWE gives human text. Its writers
    are native when their first language is English. An AI rewrite of an AI essay and a DIPPER
    paraphrase are marked as attacked.
    """
    db = sqlite3.connect(root / "database.db")
    rows = db.execute("""
        select a.id, a.answer, a.is_human, a.question_id, q.dataset_id, j.model, j.prompt_mode, h.L1,
               a.created_at
        from answers a join questions q on q.id = a.question_id
        left join jobs j on j.id = a.job_id left join human_meta h on h.answer_id = a.id
        where q.dataset_id in (1, 3) and a.answer is not null""").fetchall()
    out = []
    for aid, text, is_human, qid, ds, model, mode, l1, created in rows:
        common = dict(source="gede", source_id=aid, domain="student_essay", group_key=f"question/{qid}",
                      license=GEDE_LICENSE)
        if is_human:
            group = "unknown" if l1 is None else "native" if l1 == "English" else "nonnative"
            out.append(_record(text, label="human", author_group=group, generator=None,
                               date_written="before 2008", variant=GEDE_DATASETS[ds], **common))
        elif mode in GEDE_PLAIN or mode in GEDE_EDITED:
            out.append(_record(text, label="ai" if mode in GEDE_PLAIN else "ai_edited", author_group=None,
                               generator=model, date_written=created[:10], variant=mode, **common))
        else:  # "dipper-<job>" or "rewrite-<job>": a paraphrase of an AI essay
            out.append(_record(text, label="ai", author_group=None, generator=model, date_written=created[:10],
                               variant=mode.split("-")[0], flags=("attacked",), **common))
    return out


def ghostbuster(root: Path) -> list[dict]:
    """Ghostbuster essays (Verma et al.): IvyPanda essays and essays by GPT 3.5 and Claude on their prompts.

    The rows named "prompts" hold the prompts, not essays, and are left out. `file_number` names the
    prompt, so it is the group.
    """
    import pyarrow.parquet as pq
    out = []
    for r in pq.read_table(root / "train-00000-of-00001.parquet").to_pylist():
        if r["model"] == "prompts":
            continue
        human = r["model"] == "human"
        generator = None if human else "claude (2023)" if r["model"] == "claude" else "gpt-3.5-turbo (2023)"
        out.append(_record(r["text"], "ghostbuster", f"{r['model']}/{r['file_number']}", "human" if human else "ai",
                           "unknown" if human else None, "student_essay", generator, f"prompt/{r['file_number']}",
                           "CC BY 3.0", "2023 or earlier", variant=r["model"]))
    return out


def dactyl(root: Path) -> list[dict]:
    """The AI student essays of the DACTYL test split.

    Its human essays are left out: their source is not stated, and they may come from PERSUADE, which may
    overlap the scorer's training data. AI essays written on an ELLIPSE prompt carry that prompt as topic.
    """
    import pyarrow.parquet as pq
    topics = {t.lower(): t for t in ELLIPSE_TOPICS}
    out = []
    for r in pq.read_table(root / "test.parquet").to_pylist():
        if r["domain"] != "student_essays" or r["model"] == "human":
            continue
        info = json.loads(r["category_info"]) if r["category_info"] not in (None, "None") else {}
        topic = topics.get(str(info.get("topic", "")).lower())
        voice = "learner" if info.get("ELL") == "True" else "plain"
        out.append(_record(r["text"], "dactyl", r["id"], "ai", None, "student_essay", r["model"],
                           f"topic/{topic}" if topic else f"text/{r['id']}", "MIT", str(r["created_at"])[:10],
                           variant=voice, topic=topic))
    return out


ICNALE_ESL = {"HKG", "PAK", "PHL", "SIN"}  # English as a second language; the other six regions are EFL
ICNALE_TOPICS = {"PTJ0": "part-time job", "SMK0": "smoking"}
CHATGPT_RELEASE = (2022, 11, 30)


def icnale(root: Path) -> list[dict]:
    """The Written Essays v2.6 of ICNALE (plan §11, item 5): two essays of 200 to 300 words per writer, by
    Asian learners of English in ten regions and by English native speakers (ENS).

    The zip is locked; the owner unzips it into `root`, and only its file dates are read from the zip. An
    essay whose file was changed after the release of ChatGPT is left out (29 files dated January 2024),
    since it cannot be shown to be untouched by AI. Both essays of a writer share one group. The level is the
    CEFR band of a learner; for ENS it is the corpus's type code (XX_1 is college students).
    """
    folder = root / "ICNALE_WE_2.6" / "WE_0_Unclassified_Unmerged"
    with zipfile.ZipFile(root / "ICNALE_WE_2.6.zip") as archive:
        changed = {Path(i.filename).name for i in archive.infolist() if i.date_time[:3] > CHATGPT_RELEASE}
    out = []
    for path in sorted(folder.glob("WE_*.txt")):
        if path.name in changed:
            continue
        _, region, task, number, *level = path.stem.split("_")
        writer = "native" if region == "ENS" else "esl" if region in ICNALE_ESL else "efl"
        out.append(_record(path.read_text(encoding="utf-8-sig"), "icnale", path.stem, "human",
                           "native" if writer == "native" else "nonnative", "student_essay", None,
                           f"writer/{region}_{number}", "ICNALE terms of use (no redistribution)",
                           "2013 or earlier (file dates)", region=region, writer_type=writer,
                           level="_".join(level), topic=ICNALE_TOPICS[task]))
    return out


PELIC_TASKS = {"1": "paragraph", "4": "essay"}  # question_type_id of the writing tasks kept


def pelic(root: Path) -> list[dict]:
    """Writing of the English Language Institute of the University of Pittsburgh, 2006 to 2012 (PELIC, plan
    §12): paragraphs and essays of students in an intensive English program, with each student's first
    language as the student entered it.

    Only the first version of an answer is kept, since later versions are revisions of the same text after
    feedback. All texts of a student share one group. The text is kept exactly as stored, outer whitespace
    included, because the input check of plan §12 needs it.
    """
    csv.field_size_limit(10 ** 9)

    def table(name):
        with (root / f"{name}.csv").open(newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    students = {r["anon_id"]: r for r in table("student_information")}
    tasks = {r["question_id"]: r["question_type_id"] for r in table("question")}
    out = []
    for r in table("answer"):
        task = PELIC_TASKS.get(tasks.get(r["question_id"], ""))
        if task is None or r["version"] != "1" or r["anon_id"] not in students:
            continue
        l1 = students[r["anon_id"]]["native_language"].strip() or "unknown"
        out.append(_record(r["text"], "pelic", r["answer_id"], "human",
                           "native" if l1.lower() == "english" else "nonnative", "student_essay", None,
                           f"student/{r['anon_id']}", "CC BY-NC-ND 4.0 (no derivatives)",
                           r["created_date"][:10], l1=l1, task=task, question_id=r["question_id"]))
    return out


TECCL_SCHOOL = {"大学": "university", "中学": "secondary", "小学": "primary", "其他": "other"}


def teccl(root: Path) -> list[dict]:
    """Ten-thousand English Compositions of Chinese Learners, version 1.1 (Xue Xizhe 2015, BFSU; plan §13):
    texts written 2010 to 2015 by Chinese learners of English in an online writing and scoring system.
    Personal academic research only, no commercial use.

    TECCL has no author id. The list of texts gives region, school level, university tier and submission year,
    and the group key joins them as a proxy; it cannot guarantee separation by author. The text is kept as
    stored; only the byte order mark of a few files is dropped, since it belongs to the file, not the text.
    """
    import xls

    head, *body = xls.rows(root / "TECCL_V1.1_list_of_texts.xls")
    assert head[:6] == ["Filename", "Prompt", "Region", "Uni type", "School/uni", "Submission year"], head
    out = []
    for name, prompt, region, tier, school, year, date, _ in body:
        text = (root / "01TECCL_V1.1_RAW" / f"{name}.txt").read_text(encoding="utf-8-sig")
        tier = f"{int(tier)}" if tier else "none"
        school = TECCL_SCHOOL[school]
        out.append(_record(text, "teccl", name, "human", "nonnative", "student_essay", None,
                           f"{region}/{school}/{tier}/{int(year)}", "TECCL: personal academic research, no commercial use",
                           f"{int(year)}-{date}", l1="Chinese", prompt=str(prompt).strip(), region=region,
                           school=school, tier=tier))
    return out


FCE_LICENSE = "CLC FCE v1.1: non-commercial research; Cambridge's written consent before publishing statistics"


def clc_fce(root: Path) -> list[dict]:
    """Cambridge Learner Corpus FCE v1.1 (Yannakoudakis et al. 2011; plan §14, item 2): answers to the First
    Certificate in English writing paper of 2000 and 2001, with the candidate's first language. Non-commercial
    research only; aggregated statistics are published only with Cambridge's prior written consent.

    One record is one answer, in the candidate's own words (`text`; the corrections are stand-off and unused).
    The group is the script, so both answers of a candidate stay together. The train, dev and test files are
    read; the outlier scripts, modified for validity tests, are not. `fce_split` keeps Cambridge's file.
    """
    folders = list(root.glob("*fce-released-dataset-1.1"))
    assert len(folders) == 1, f"expected one CLC FCE v1.1 folder in {root}, found {folders}"
    out = []
    for split in ("train", "dev", "test"):
        files = list(folders[0].glob(f"{split}*.json"))
        assert len(files) == 1, files
        for r in _jsonl(files[0]):
            year = r["session"].split("*")[1]
            out.append(_record(r["text"], "clc_fce", f"{r['id']}/{r['q']}", "human", "nonnative", "student_essay",
                               None, r["id"], FCE_LICENSE, year, l1=r["l1"], age=r.get("age"), score=r.get("score"),
                               combined_score=r.get("combined-score"), session=r["session"], q=r["q"],
                               fce_split=split))
    return out


BAWE_LICENSE = ("BAWE (LLDS 20.500.14106/2539, CC BY-NC-SA 3.0) and the conditions in each file: research only, "
                "no redistribution, quotes of at most 200 words, BAWE@warwick.ac.uk told of every publication")
BAWE_BLOCK = {"div1", "div2", "div3", "div4", "div5", "head", "p", "list", "item"}
BAWE_DROP = {"note", "figure", "table", "formula", "quote"}  # footnotes, captions, cells, placeholders, quotations


def _bawe_text(body) -> str:
    """The student's running prose: every block of the body is a paragraph. Footnotes (inline in BAWE), figures,
    tables, formula placeholders and block quotes are left out; the words that follow them are kept."""
    out = []

    def walk(el):
        if el.tag in BAWE_DROP:
            out.append(el.tail or "")
            return
        block = el.tag in BAWE_BLOCK
        out.append(("\0" if block else "") + (el.text or ""))
        for child in el:
            walk(child)
        out.append(("\0" if block else "") + (el.tail or ""))

    for part in body:
        if part.get("type") != "front-back-matter":
            walk(part)
    paragraphs = (re.sub(r"\s+", " ", p).strip() for p in "".join(out).split("\0"))
    return "\n\n".join(p for p in paragraphs if p)


def bawe(root: Path) -> list[dict]:
    """British Academic Written English corpus (Nesi and Gardner; plan §15): 2,761 assessed assignments of
    students at Warwick, Reading and Oxford Brookes, 2000 to 2007, with each writer's first language.

    Read from the LLDS zip without extracting it. One record is one assignment; the group is the student, so all
    texts of one writer stay together. The writer is native when the first language is English. The header's
    metadata is kept; `bawe_words` is the corpus's own word count of the whole assignment, and `title` and
    `module` are the assignment and module titles, which prompt the AI essays of plan §15 and never go to git.
    """
    import xml.etree.ElementTree as ET

    with zipfile.ZipFile(root / "2539.zip") as z:
        names = sorted(n for n in z.namelist()
                       if n.startswith("download/CORPUS_ByDiscipline/") and n.endswith(".xml"))
        out = []
        for name in names:
            tei = ET.fromstring(z.read(name))
            head = {p.get("n"): (p.text or "").strip() for p in tei.iter("p") if p.get("n")}
            l1 = head.get("first language", "")
            title = tei.find("teiHeader/fileDesc/titleStmt/title")
            out.append(_record(_bawe_text(tei.find("text/body")), "bawe", tei.get("id").lstrip("_"), "human",
                               "native" if l1 == "English" else "nonnative" if l1 else "unknown", "student_essay",
                               None, head.get("student ID"), BAWE_LICENSE, head.get("date"), l1=l1,
                               student=head.get("student ID"), level=head.get("level"),
                               genre_family=head.get("genre family"), discipline=head.get("discipline"),
                               disciplinary_group=head.get("disciplinary group"), education=head.get("education"),
                               authors=head.get("number of authors"), bawe_words=head.get("number of words"),
                               title=(title.text or "").strip() if title is not None else "",
                               module=head.get("module title", "")))
    assert len(out) == 2761, f"expected the 2,761 BAWE assignments, found {len(out)}"
    return out


SE_LICENSE = ("Stack Exchange dump of April 2024 (Internet Archive item stackexchange): CC BY-SA 3.0 and 4.0, "
              "attribution")
SE_SITES = {"ell": "English Language Learners", "travel": "Travel", "workplace": "The Workplace",
            "cooking": "Seasoned Advice"}
SE_FROM, SE_UNTIL = "2018-01-01", "2022-11-30"  # creation dates kept: from the first, before the second
SE_DROP_BLOCK = re.compile(r"<(pre|code|blockquote|table)\b.*?</\1>", re.S | re.I)
SE_FENCE = re.compile(r"^ {0,3}(```|~~~).*?^ {0,3}\1[^\n]*$", re.S | re.M)


def _se_text(md: str) -> str:
    """The writer's own prose of a Stack Exchange post: markdown and HTML to plain text. Code (fenced, indented,
    inline), block quotes, images, tables and link targets are left out; the text of a link is kept."""
    import html

    md = SE_FENCE.sub("", SE_DROP_BLOCK.sub("", md.replace("\r\n", "\n")))
    kept, prev = [], "blank"  # prev: what the line before was, "blank", "dropped" (code, quote...) or "text"
    for line in md.split("\n"):
        indented = line.startswith(("    ", "\t")) and prev != "text"  # a markdown code block
        if indented or re.match(r"^\s*>", line) or re.match(r"^\s*\|.*\|\s*$", line) \
                or re.match(r"^\s*\[[^\]]+\]:\s*\S+", line):
            kept.append("")  # a dropped line ends the paragraph before it
            prev = "dropped"
            continue
        kept.append(line)
        prev = "text" if line.strip() else "blank"
    text = "\n".join(kept)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|!\[[^\]]*\]\[[^\]]*\]", "", text)      # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)|\[([^\]]+)\]\[[^\]]*\]", lambda m: m.group(1) or m.group(2), text)
    text = re.sub(r"`[^`\n]*`", "", text)                                          # inline code
    text = re.sub(r"<[^>]+>", " ", text)                                           # other HTML tags
    text = re.sub(r"https?://\S+", "", text)                                       # bare links
    text = re.sub(r"^[ \t]{0,3}#{1,6}[ \t]*(.*)$", r"\n\1\n", text, flags=re.M)   # a heading is its own paragraph
    text = re.sub(r"^[ \t]*([-*+]|\d+\.)[ \t]+", "", text, flags=re.M)            # list markers
    text = re.sub(r"(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1", r"\2", text)              # emphasis markers
    paragraphs = (re.sub(r"\s+", " ", p).strip() for p in html.unescape(text).split("\n\n"))
    return "\n\n".join(p for p in paragraphs if p)


def _xml_rows(archive: Path, member: str):
    """The attributes of every <row> of one XML file inside a 7z archive, streamed through bsdtar (named `tar` on
    Windows, which ships libarchive's bsdtar under that name)."""
    import os
    import shutil
    import subprocess
    import xml.etree.ElementTree as ET

    # GNU tar (as in Git Bash) cannot read 7z, so the first candidate that reports itself as bsdtar is used.
    candidates = [shutil.which("bsdtar"), shutil.which("tar")]
    if os.name == "nt":
        candidates.append(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe"))
    tar = next((c for c in candidates if c and os.path.exists(c) and "bsdtar" in subprocess.run(
        [c, "--version"], capture_output=True, text=True).stdout), None)
    if tar is None:
        raise SystemExit("reading the Stack Exchange dumps needs bsdtar (libarchive)")
    proc = subprocess.Popen([tar, "-xOf", str(archive), member], stdout=subprocess.PIPE)
    try:
        for _, el in ET.iterparse(proc.stdout):
            if el.tag == "row":
                yield el.attrib
            el.clear()
    finally:
        proc.stdout.close()
        if proc.wait() != 0:
            raise SystemExit(f"bsdtar could not read {member} of {archive}")


def stackexchange(root: Path, site: str) -> list[dict]:
    """Questions and answers of one Stack Exchange site (plan §16, item 2), as first posted.

    The text is the initial body (PostHistory type 2), so no later edit is read, of a post created from SE_FROM to
    before SE_UNTIL, owned by a user, not community wiki, and written by its owner. `title` is the question's title
    (an answer's question for an answer), which prompts AI texts and never goes to git; the group is the user, so
    the texts of one writer stay together.
    """
    archive = root / f"{site}.stackexchange.com.7z"
    posts, titles = {}, {}
    for r in _xml_rows(archive, "Posts.xml"):
        if r.get("PostTypeId") == "1":
            titles[r["Id"]] = r.get("Title", "")
        if (r.get("PostTypeId") in ("1", "2") and SE_FROM <= r["CreationDate"] < SE_UNTIL
                and r.get("OwnerUserId") and not r.get("CommunityOwnedDate")):
            posts[r["Id"]] = r
    out = []
    for h in _xml_rows(archive, "PostHistory.xml"):
        p = posts.get(h.get("PostId"))
        if h.get("PostHistoryTypeId") != "2" or p is None or h.get("UserId") != p["OwnerUserId"]:
            continue
        question = p["PostTypeId"] == "1"
        out.append(_record(_se_text(h.get("Text", "")), f"stackexchange_{site}", p["Id"], "human",
                           "learner" if site == "ell" and question else "unknown", "qa", None,
                           f"user/{p['OwnerUserId']}", SE_LICENSE, p["CreationDate"][:10], site=site,
                           site_name=SE_SITES[site], post_type="question" if question else "answer",
                           user=p["OwnerUserId"], title=titles.get(p["Id"] if question else p.get("ParentId"), "")))
    return out


WN_LICENSE = "English Wikinews: CC BY 2.5 since 25 Sep 2005, public domain before"
WN_UNTIL = "2022-11-30"
WN_END = re.compile(r"^==+[ \t]*(sources?|related news|external links?|see also)[ \t]*==+", re.I | re.M)


def _innermost(pattern: str, text: str, repl=" ") -> str:
    """`text` with every match of `pattern` replaced, innermost first, until none is left (nested templates)."""
    rx = re.compile(pattern, re.S)
    while True:
        new = rx.sub(repl, text)
        if new == text:
            return new
        text = new


def _wikinews_text(wikitext: str) -> str:
    """The article's prose: wikitext to plain text. Comments, references, templates, tables, files, categories and
    headings are left out, and everything from the Sources, Related news, External links or See also heading on;
    the text of a link is kept."""
    import html

    t = WN_END.split(wikitext, maxsplit=1)[0]
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", t, flags=re.S | re.I)
    t = _innermost(r"\{\{[^{}]*\}\}", t)                         # templates
    t = _innermost(r"\{\|(?:(?!\{\|).)*?\|\}", t)                # tables
    t = _innermost(r"\[\[([^\[\]]*)\]\]", t, _wiki_link)            # links, innermost first
    t = re.sub(r"\[https?://\S+\s+([^\]]*)\]", r"\1", t)          # external links keep their text
    t = re.sub(r"\[?https?://\S+\]?", "", t)
    t = re.sub(r"^=+.*?=+[ \t]*$", "", t, flags=re.M)               # headings
    t = re.sub(r"'{2,}", "", t)                                   # bold and italic
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"^[*#:;]+[ \t]*", "", t, flags=re.M)
    paragraphs = (re.sub(r"\s+", " ", p).strip() for p in html.unescape(t).split("\n\n"))
    return "\n\n".join(p for p in paragraphs if p)


def _wiki_link(m) -> str:
    """A wiki link's text: nothing for a file, image, media or category link, else the part after the last bar."""
    target = m.group(1).lstrip(":")
    if re.match(r"(?i)(file|image|media|category)\s*:", target):
        return ""
    return target.rsplit("|", 1)[-1]


def wikinews(root: Path) -> list[dict]:
    """Published articles of English Wikinews (plan §16, item 2): main namespace, not redirects, carrying the publish
    template, with a latest revision dated before WN_UNTIL, so the text read is the one published before ChatGPT.
    `title` is the headline, which prompts AI texts and never goes to git; each article is its own group."""
    import bz2
    import xml.etree.ElementTree as ET

    out = []
    with bz2.open(root / "enwikinews-latest-pages-articles.xml.bz2") as fh:
        for _, el in ET.iterparse(fh):
            if not el.tag.endswith("}page"):
                continue
            ns = el.tag[:-4]
            rev = el.find(f"{ns}revision")
            wikitext = rev.findtext(f"{ns}text") or ""
            stamp = rev.findtext(f"{ns}timestamp") or ""
            if (el.findtext(f"{ns}ns") == "0" and el.find(f"{ns}redirect") is None and stamp < WN_UNTIL
                    and re.search(r"\{\{\s*publish", wikitext, re.I)):
                date = re.search(r"\{\{\s*date\s*\|\s*([^}|]+)", wikitext, re.I)
                out.append(_record(_wikinews_text(wikitext), "wikinews", el.findtext(f"{ns}id"), "human", "unknown",
                                   "news", None, f"article/{el.findtext(f'{ns}id')}", WN_LICENSE,
                                   date.group(1).strip() if date else stamp[:10], revised=stamp[:10],
                                   title=el.findtext(f"{ns}title")))
            el.clear()
    return out


def generated(root: Path, name: str, flags=()) -> list[dict]:
    """Essays written for this project from `essay_tasks` (plan §10), with their records.jsonl."""
    out = []
    for r in _jsonl(root / "records.jsonl"):
        text = (root / f"{r['id']}.txt").read_text(encoding="utf-8")
        group = r.get("group", f"topic/{r['topic']}")  # essays on the ICNALE topics are each their own group
        out.append(_record(text, name, r["id"], "ai", None, "student_essay", r["generator"], group,
                           "written for this project", r["written_at"][:10], flags=flags,
                           variant=f"{r['kind']}/{r['voice']}", topic=r["topic"]))
    return out


def ellipse_topic(record: dict) -> str | None:
    """The ELLIPSE prompt of an ELLIPSE essay, read from its group key."""
    m = re.fullmatch(r"ellipse/prompt/(.+)", record["group_key"])
    return m.group(1) if m else None


def load_all_v2(root: Path) -> list[dict]:
    """Every record of the corpora of eval_plan_v2: those of eval_v1 plus the ones added in plan §10."""
    out = load_all(root)
    for r in out:
        r["topic"] = ellipse_topic(r)
    out += gede(root / "gede") + ghostbuster(root / "ghostbuster") + dactyl(root / "dactyl")
    out += generated(root / "generated" / "claude", "claude_essays", flags=("seen_before_freeze",))
    if (root / "generated" / "qwen" / "records.jsonl").exists():
        out += generated(root / "generated" / "qwen", "qwen_essays")
    return out


def load_all_v3(root: Path) -> list[dict]:
    """Every record of the calib and test sources of eval_plan_v3 (plan §11, item 5)."""
    return (icnale(root / "icnale") + generated(root / "generated" / "olmo", "olmo_essays")
            + generated(root / "generated" / "olmo_icnale", "olmo_icnale"))


def load_all_v4(root: Path) -> list[dict]:
    """Every record of the calib and test sources of eval_plan_v4 (plan §12)."""
    return pelic(root / "pelic")


def teccl_ai(root: Path) -> list[dict]:
    """AI essays on the prompts of TECCL test texts, written for eval_plan_v5 (plan §13, item 4) by
    eval/generate_teccl_ai_v5.py. Every essay is kept, dropped ones included; the manifest applies the word floor.
    A group is a generator and a prompt."""
    out = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        for r in _jsonl(folder / "records.jsonl"):
            text = (folder / f"{r['id']}.txt").read_text(encoding="utf-8")
            out.append(_record(text, "teccl_ai", r["id"], "ai", None, "student_essay", r["generator"],
                               f"{r['generator']}/{r['prompt_key']}", "written for this project",
                               r["written_at"][:10], voice=r["voice"], school=r["school"],
                               target_words=r["target_words"], prompt_key=r["prompt_key"]))
    return out


def load_all_v5(root: Path, ai: bool = True) -> list[dict]:
    """Every record of the new sources of eval_plan_v5 (plan §13): TECCL, and the AI essays for its test."""
    return teccl(root / "teccl") + (teccl_ai(root / "generated/teccl_v5") if ai else [])


def load_all(root: Path) -> list[dict]:
    """Every record of every corpus under `root`, in a fixed order."""
    return (ellipse(root / "ellipse") + textsight(root / "textsight") + meld(root / "meld")
            + liang(root / "liang"))
