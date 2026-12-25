"""Entity-grounded novelty (plan Section 5.2): the record, the same-entity lookup and the placebo record.

A local statement is a sentence that names an entity on the campus-year grounding list (primary tiers),
found by the same case-insensitive longest match as grounding. It is new if its content is not already in
the campus's published record:

* The record of a piece is every news and opinion sentence of the same campus dated before the piece's
  publication day and within the 24 months before it, cleaned of page text, with quoted speech kept (a
  column that restates what a dean told the paper adds nothing new). The writer's own earlier pieces are
  part of it; a version leaves them out.
* A statement is compared only with record sentences that mention the same entity, with every name masked
  in both, so that the shared name cannot decide the match.
* Placebo record: the same number of name-masked sentences from another campus's record in the same
  months, about an entity of the same type and tier. They share the topic but cannot state the same fact.
  Excess similarity is the highest similarity to the same-entity record minus the highest similarity to
  the placebo sentences.
* The statement is new if its excess similarity is below one threshold and the share of its content-word
  three-word sequences found in the same-entity record is below a second (both set in task 11 on Cornell).
  It also counts as new if a number or date in it differs from those in the closest record sentences about
  the entity (a changed number), or if the entity first appears in the record after the piece's date (an
  early mention). Novelty is reported by route.

Before the frozen run, a held-out campus's text after 2021 is never read: as the scored campus, as record,
or as placebo (guards below). Thresholds are arguments, never constants, until the novelty commit.
"""
import bisect
import collections
import hashlib
import os
import re

import numpy as np
import pandas as pd

from .grounding import GROUNDING, candidate_hits, normalize_name, normalize_text_words
from .settings import HELD_OUT, SEED

NOVELTY = dict(record_months=24, trigram=3, closest_for_numbers=3, placebo_max=200)
ENCODERS = {'minilm': 'sentence-transformers/all-MiniLM-L6-v2', 'mpnet': 'sentence-transformers/all-mpnet-base-v2'}
# Fitted on the Cornell development labels on Dec 24 (scripts/09_collapse_wild/novelty_fit.py): MPNet, read on the
# 48 news follow-ups, with the same-quantity number rule. Not yet committed as the novelty freeze.
NOVELTY_CONFIG = dict(encoder='mpnet', t_excess=0.145, t_trigram=0.30, number_rule='same_quantity')
MASK = 'someone'

STOPWORDS = set("""a an the and or but if then so of to in on at by for with from as is are was were be been being
this that these those it its it's they them their there here he she his her him we our us you your i me my mine
not no nor do does did done have has had having will would shall should can could may might must about into over
under than too very just also more most such only own same other any each few some all both what which who whom
whose when where why how up down out off again further once s t""".split())

NUMBER_WORDS = {w: i for i, w in enumerate(
    'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
    'seventeen eighteen nineteen twenty'.split())}
NUMBER_WORDS.update({'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80,
                     'ninety': 90, 'hundred': 100, 'thousand': 1000, 'dozen': 12})
MONTHS = {m: k + 1 for k, m in enumerate('january february march april may june july august september october '
                                         'november december'.split())}
UNIT_DAYS = {'day': 1, 'days': 1, 'week': 7, 'weeks': 7, 'month': 30, 'months': 30, 'year': 365, 'years': 365}

STANCE_VERBS = {'think', 'believe', 'argue', 'feel', 'hope', 'wish', 'want', 'know', 'agree', 'disagree', 'suppose',
                'guess', 'doubt', 'wonder', 'understand', 'expect', 'urge', 'propose', 'suggest', 'mean', 'say',
                'contend', 'maintain', 'insist', 'claim', 'worry', 'fear', 'love', 'hate', 'like', 'prefer'}
PUBLICATION_OBJECT = re.compile(r'\b(read|saw|seen|noticed)\b.{0,40}\b(in|on) (the )?(sun|daily|paper|article|column|'
                                r'newspaper|news|op-ed|editorial)\b', re.I)


# ----------------------------------------------------------------------------- guards and masking

def guard_dates(campus, dates):
    """Refuse to read held-out text after 2021 before the frozen run (CW_FROZEN_RUN=1)."""
    if campus in HELD_OUT and os.environ.get('CW_FROZEN_RUN') != '1' and (pd.Series(dates) >= '2022-01-01').any():
        raise RuntimeError(f'{campus} is held out: no post-2021 text before the frozen run')


def mask_sentence(text, entity_strings, names, max_n=GROUNDING['max_name_words']):
    """The sentence lowercased with every name replaced by one plain word: entity strings the model found
    in it and any phrase matching a candidate list name (longest match first)."""
    words = normalize_text_words(text)
    ents = {' '.join(normalize_text_words(e)) for e in entity_strings} - {''}
    out, i = [], 0
    while i < len(words):
        for n in range(min(max_n, len(words) - i), 0, -1):
            g = ' '.join(words[i:i + n])
            if g in ents or g in names:
                if not out or out[-1] != MASK:
                    out.append(MASK)
                i += n
                break
        else:
            out.append(words[i])
            i += 1
    return ' '.join(out)


def content_trigrams(masked, k=NOVELTY['trigram']):
    """Three-word sequences of consecutive content words (stopwords and the mask word dropped)."""
    w = [x for x in masked.split() if x not in STOPWORDS and x != MASK]
    return {' '.join(w[i:i + k]) for i in range(len(w) - k + 1)}


def numbers_in(text):
    """Numbers and dates in a sentence after normalization: '14 days' and 'two weeks' are both ('days', 14);
    bare numbers are ('n', value); months are ('month', k); years are ('year', yyyy); percents ('pct', v)."""
    t = text.lower().replace(',', '')
    toks = re.findall(r"\d+(?:\.\d+)?%?|[a-z]+", t)
    out = set()
    for i, tok in enumerate(toks):
        val = None
        if re.fullmatch(r"\d+(?:\.\d+)?%?", tok):
            if tok.endswith('%'):
                out.add(('pct', float(tok[:-1])))
                continue
            val = float(tok)
        elif tok in NUMBER_WORDS:
            val = float(NUMBER_WORDS[tok])
        elif tok in MONTHS:
            out.add(('month', MONTHS[tok]))
            continue
        if val is None:
            continue
        nxt = toks[i + 1] if i + 1 < len(toks) else ''
        if nxt in UNIT_DAYS:
            out.add(('days', val * UNIT_DAYS[nxt]))
        elif nxt in ('percent', 'pct'):
            out.add(('pct', val))
        elif 1900 <= val <= 2100 and float(val).is_integer():
            out.add(('year', val))
        else:
            out.add(('n', val))
    return out


def changed_number(statement, closest_record):
    """True if the statement carries a number or date that none of the closest record sentences carries."""
    s = numbers_in(statement)
    if not s:
        return False
    r = set().union(*(numbers_in(x) for x in closest_record)) if closest_record else set()
    return bool(s - r)


MULTIPLIERS = {'thousand': 1e3, 'million': 1e6, 'billion': 1e9}
UNIT_SKIP = STOPWORDS | {'more', 'additional', 'new', 'extra', 'total', 'percent', 'pct'}


def quantities_in(text):
    """Numbers and dates with what they count (Dec 24 rule): each item is (kind, unit, value). Kinds and values
    follow numbers_in. For a bare number the unit is the next content word ('23 students' gives
    ('n', 'students', 23)), after an optional thousand, million or billion that scales the value; with no
    content word after it the unit is ''. Days, percents, years and months use their kind as the unit."""
    t = text.lower().replace(',', '')
    toks = re.findall(r"\d+(?:\.\d+)?%?|[a-z]+", t)
    out = set()
    for i, tok in enumerate(toks):
        if re.fullmatch(r"\d+(?:\.\d+)?%?", tok):
            if tok.endswith('%'):
                out.add(('pct', 'pct', float(tok[:-1])))
                continue
            val = float(tok)
        elif tok in NUMBER_WORDS:
            val = float(NUMBER_WORDS[tok])
        elif tok in MONTHS:
            out.add(('month', 'month', MONTHS[tok]))
            continue
        else:
            continue
        k = i + 1
        if k < len(toks) and toks[k] in MULTIPLIERS:
            val *= MULTIPLIERS[toks[k]]
            k += 1
        nxt = toks[k] if k < len(toks) else ''
        if nxt in UNIT_DAYS:
            out.add(('days', 'days', val * UNIT_DAYS[nxt]))
        elif nxt in ('percent', 'pct'):
            out.add(('pct', 'pct', val))
        elif 1900 <= val <= 2100 and float(val).is_integer() and k == i + 1:
            out.add(('year', 'year', val))
        else:
            while k < len(toks) and (toks[k] in UNIT_SKIP or not toks[k].isalpha()):
                k += 1
            unit = toks[k] if k < len(toks) and k <= i + 4 else ''
            out.add(('n', unit, val))
    return out


def changed_quantity(statement, closest_record):
    """The Dec 24 number rule: True if the statement gives a value for a quantity (same kind and unit) that one
    of the closest record sentences also gives, and no closest sentence gives that same value. A number the
    record never mentions, or a bare number with no unit, does not count, so a repeated claim with an extra
    figure added is not new by this route; the dissimilarity route can still find it new."""
    s = quantities_in(statement)
    if not s or not closest_record:
        return False
    r = set().union(*(quantities_in(x) for x in closest_record))
    seen = {(k, u) for k, u, _ in r}
    return any((k, u) in seen and (k, u, v) not in r for k, u, v in s if u)


def is_experience(doc, has_campus_entity):
    """A concrete experience of the writer's own (plan Section 5.2): first-person singular subject, an event
    verb in the past or present perfect, a named campus entity in the sentence; stance verbs and sentences
    about something the writer read in a publication do not count. `doc` is a spaCy-parsed sentence."""
    if not has_campus_entity or PUBLICATION_OBJECT.search(doc.text):
        return False
    for tok in doc:
        if tok.lower_ == 'i' and tok.dep_ in ('nsubj', 'nsubjpass'):
            v = tok.head
            if v.lemma_.lower() in STANCE_VERBS:
                continue
            perfect = v.tag_ == 'VBN' and any(c.lemma_ == 'have' for c in v.children if c.dep_ == 'aux')
            if v.tag_ == 'VBD' or perfect:
                return True
    return False


# ----------------------------------------------------------------------------- the record

class SentenceStore:
    """Every record sentence of one campus (news and opinion, quoted speech kept), with the list names it
    mentions, and a same-entity lookup by date.

    `sentences` is one list of sentence texts per article in `df` (quotes kept); `names` is the candidate
    name set the store indexes (the campus's grounding candidates); `entity_strings` is one set per article
    of the strings the entity model found, used for masking."""

    def __init__(self, campus, df, sentences, names, entity_strings):
        guard_dates(campus, df.date)
        self.campus = campus
        self.names = names
        rows = []
        for i, (aid, desk, date, writer, ss) in enumerate(zip(df.article_id, df.desk, df.date, df.writer, sentences)):
            hits = candidate_hits(ss, names)
            for j, (s, h) in enumerate(zip(ss, hits)):
                rows.append((aid, desk, date, writer, i, j, s, h))
        self.s = pd.DataFrame(rows, columns=['article_id', 'desk', 'date', 'writer', 'row', 'j', 'text', 'names'])
        self.s['day'] = self.s.date.values.astype('datetime64[D]').astype(np.int64)
        self.ents = entity_strings
        order = np.argsort(self.s.day.to_numpy(), kind='stable')
        index = collections.defaultdict(list)
        for sid in order:
            for n in self.s.names.iat[sid]:
                index[n].append(int(sid))
        self.index = {n: np.array(v) for n, v in index.items()}
        self.days = self.s.day.to_numpy()
        self.first_day = {n: int(self.days[v[0]]) for n, v in self.index.items()}
        self._masked = {}

    @staticmethod
    def window(date, months=NOVELTY['record_months']):
        """The record window of a piece: from 24 calendar months before its date to the day before it."""
        d = pd.Timestamp(date).normalize()
        lo = d - pd.DateOffset(months=months)
        return int(np.datetime64(lo, 'D').astype(np.int64)), int(np.datetime64(d, 'D').astype(np.int64))

    def record(self, name, date, exclude_article=None, exclude_writer=None, desks=('news', 'opinion'),
               months=NOVELTY['record_months']):
        """Sentence IDs of the record that mention `name`, dated in the piece's window."""
        ids = self.index.get(name)
        if ids is None:
            return np.array([], dtype=int)
        lo, hi = self.window(date, months)
        d = self.days[ids]
        a, b = bisect.bisect_left(d, lo), bisect.bisect_left(d, hi)
        sel = ids[a:b]
        if len(sel) == 0:
            return sel
        keep = self.s.desk.to_numpy()[sel]
        mask = np.isin(keep, list(desks))
        if exclude_article is not None:
            mask &= self.s.article_id.to_numpy()[sel] != exclude_article
        if exclude_writer:
            mask &= self.s.writer.to_numpy()[sel] != exclude_writer
        return sel[mask]

    def early_mention(self, name, date):
        """True if the entity's first sentence in this campus's text comes on or after the piece's date."""
        f = self.first_day.get(name)
        return f is None or f >= int(np.datetime64(pd.Timestamp(date).normalize(), 'D').astype(np.int64))

    def masked(self, sid):
        """The name-masked text of one record sentence (cached)."""
        if sid not in self._masked:
            r = self.s.iloc[sid]
            self._masked[sid] = mask_sentence(r.text, self.ents[r.row], self.names)
        return self._masked[sid]

    def build_trigram_index(self):
        """An index from each content trigram to the sentences (among those that name a list entity) whose
        masked text holds it. It only speeds up the trigram share; the result is the same without it."""
        index = collections.defaultdict(list)
        for sid in np.flatnonzero(self.s.names.map(len).to_numpy() > 0):
            for t in content_trigrams(self.masked(int(sid))):
                index[t].append(int(sid))
        self.tri_index = {t: np.array(v) for t, v in index.items()}

    def trigram_share(self, masked, rec):
        """Share of the statement's content trigrams found in the record sentences `rec`."""
        tri = content_trigrams(masked)
        if not tri:
            return 0.0
        if getattr(self, 'tri_index', None) is None:
            rec_tri = set().union(*(content_trigrams(self.masked(int(s))) for s in rec))
            return len(tri & rec_tri) / len(tri)
        rec = np.asarray(rec)
        found = sum(1 for t in tri if t in self.tri_index and np.isin(self.tri_index[t], rec).any())
        return found / len(tri)

    def window_by_type(self, date, types, wanted):
        """Sentence IDs in the window that mention an entity of the wanted (type, tier)."""
        if getattr(self, '_types_id', None) != id(types):
            index = collections.defaultdict(set)
            for n, ids in self.index.items():
                index[types.get(n)].update(ids.tolist())
            self._type_index = {t: np.array(sorted(v, key=lambda s: (self.days[s], s))) for t, v in index.items()}
            self._types_id = id(types)
        ids = self._type_index.get(wanted)
        if ids is None:
            return np.array([], dtype=int)
        lo, hi = self.window(date)
        d = self.days[ids]
        return ids[bisect.bisect_left(d, lo):bisect.bisect_left(d, hi)]


def entity_types(df, cache_ents, names, tiers):
    """The (spaCy label, tier) of each list name: its most frequent entity label in the campus's text and
    the labeller's tier. `cache_ents` is one set of (text, label) pairs per article."""
    votes = collections.defaultdict(collections.Counter)
    for ents in cache_ents:
        for text, label in ents:
            n = normalize_name(text)
            if n in names:
                votes[n][label] += 1
    return {n: (votes[n].most_common(1)[0][0] if votes[n] else 'UNK', tiers.get(n, 'unlabelled')) for n in names}


# ----------------------------------------------------------------------------- embeddings and similarity

def encoder_device():
    """'mps' (the Apple GPU) when it is available, else 'cpu'. CW_ENCODER_DEVICE overrides it. Added Dec 24 because
    MPNet on the CPU takes about a second per statement, too slow for the held-out statements; the GPU gives the
    same decisions on the development items (embeddings agree to about 1e-6)."""
    forced = os.environ.get('CW_ENCODER_DEVICE')
    if forced:
        return forced
    import torch
    return 'mps' if torch.backends.mps.is_available() else 'cpu'


class Encoder:
    """A pretrained sentence encoder, used as it is, on the Apple GPU when available (else the CPU), with an
    in-memory cache by text."""

    def __init__(self, key, device=None):
        if os.path.exists('/Volumes/TheodoreMui/hf_cache'):
            os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        from sentence_transformers import SentenceTransformer
        self.key = key
        self.device = device or encoder_device()
        self.model = SentenceTransformer(ENCODERS[key], device=self.device)
        self.batch = 128 if self.device == 'mps' else 64
        self.cache = {}

    def __call__(self, texts):
        todo = [t for t in dict.fromkeys(texts) if t not in self.cache]
        if todo:
            emb = self.model.encode(todo, batch_size=self.batch, normalize_embeddings=True, show_progress_bar=False)
            self.cache.update(zip(todo, emb))
        return np.stack([self.cache[t] for t in texts]) if texts else np.zeros((0, 1))


def placebo_ids(placebo_store, date, wanted_type, k, placebo_types, seed_key):
    """k sentence IDs from another campus's record in the same months about an entity of the same type and
    tier, drawn with a seed fixed by the statement, so the draw is the same on every run."""
    pool = placebo_store.window_by_type(date, placebo_types, wanted_type)
    if len(pool) == 0:
        return pool
    rng = np.random.default_rng(int(hashlib.sha1(f'{SEED}|{seed_key}'.encode()).hexdigest()[:8], 16))
    return rng.choice(pool, size=min(k, len(pool), NOVELTY['placebo_max']), replace=False)


def statement_features(text, ents, name, date, store, encoder, placebo_store, types, placebo_types,
                       exclude_article=None, exclude_writer=None, seed_key=''):
    """Everything novelty needs to decide one statement about one entity, before any threshold:
    the same-entity record size, highest similarity to it, highest similarity to the placebo record,
    their difference (excess), the content-trigram overlap share, the changed-number flag and the
    early-mention flag."""
    rec = store.record(name, date, exclude_article, exclude_writer)
    masked = mask_sentence(text, ents, store.names)
    out = dict(name=name, record_n=int(len(rec)), early=store.early_mention(name, date))
    if len(rec) == 0:
        out.update(sim_record=np.nan, sim_placebo=np.nan, excess=np.nan, trigram_share=0.0, changed_number=False,
                   changed_quantity=False)
        return out
    rec_masked = [store.masked(int(s)) for s in rec]
    e = encoder([masked] + rec_masked)
    sims = e[1:] @ e[0]
    out['sim_record'] = float(sims.max())
    pl = placebo_ids(placebo_store, date, types.get(name), len(rec), placebo_types, seed_key) \
        if placebo_store is not None else np.array([], dtype=int)
    if len(pl):
        pe = encoder([placebo_store.masked(int(s)) for s in pl])
        out['sim_placebo'] = float((pe @ e[0]).max())
    else:
        out['sim_placebo'] = np.nan
    out['excess'] = out['sim_record'] - out['sim_placebo'] if len(pl) else np.nan
    out['trigram_share'] = store.trigram_share(masked, rec)
    closest = [store.s.text.iat[int(rec[k])] for k in np.argsort(-sims)[:NOVELTY['closest_for_numbers']]]
    out['changed_number'] = changed_number(text, closest)
    out['changed_quantity'] = changed_quantity(text, closest)
    return out


def decide(features, t_excess, t_trigram, number_rule='any'):
    """The route by which a statement is new, or None if it is not new.

    number_rule picks the changed-number flag: 'any' (the Dec 21 rule, kept as the default so that older
    outputs and tests are unchanged) or 'same_quantity' (the Dec 24 rule chosen for the novelty commit).

    A statement with no same-entity sentence in its 24-month record is new: an early mention if the
    entity first appears in the campus's text only on or after the piece's date, otherwise 'absent' (the
    entity was covered, but not in the window). Then a dissimilar statement (excess below t_excess and
    trigram share below t_trigram), then a changed number."""
    if features['record_n'] == 0:
        return 'early' if features['early'] else 'absent'
    if features['excess'] == features['excess'] and features['excess'] < t_excess \
            and features['trigram_share'] < t_trigram:
        return 'dissimilar'
    flag = features['changed_quantity'] if number_rule == 'same_quantity' else features['changed_number']
    if flag:
        return 'number'
    return None
