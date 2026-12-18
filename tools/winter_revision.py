#!/usr/bin/env python3
"""Генератор сторінки blog/winter-revision/index.html (зимове повторення, 2 клас, v2).

Запуск (потрібен Pillow — він є в середовищі mflux):

    ~/.cache/mflux-venv/bin/python blog/tools/winter_revision.py

Що робить:
  1. обрізає білі поля навколо потрібних картинок -> img/art/<name>-c.jpg (наявні файли не чіпає);
  2. збирає index.html із winter_revision/winter.css і winter.js (усе вбудоване в сторінку);
  3. друкує список фраз для озвучення (data-say) і слів без mp3.
Звук фраз: python3 blog/tools/voice.py (Libby, edge-tts).
"""
import html
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BLOG = os.path.normpath(os.path.join(HERE, '..'))
ART = os.path.join(BLOG, 'img', 'art')
AUDIO = os.path.join(BLOG, 'audio')
OUT = os.path.join(BLOG, 'winter-revision', 'index.html')
SUFFIX = ' Спробуй ще раз 🙂'
SB_SUFFIX = ' Ще раз 🙂'   # у «Склади речення» підказки довші, тож закінчення коротше
# Підказка разом із закінченням не має бути довшою: виміряно на 360 px, 3 рядки в 2-рядковому .result починаються з ~75 знаків
MAX_FULL = 72
rnd = random.Random(2026)


# ───────────────────────── допоміжне ─────────────────────────
def esc(s):
    """Екранування без апострофа: гейт шукає mp3 за точним текстом data-say."""
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


NOCROP = {'small-mouse'}   # розмір картинки — і є значення слова
CROPPED = []


def _crop(name):
    """Створює img/art/<name>-c.jpg, якщо навколо предмета багато білого поля."""
    src, dst = os.path.join(ART, name + '.jpg'), os.path.join(ART, name + '-c.jpg')
    if os.path.exists(dst) or not os.path.exists(src):
        return os.path.exists(dst)
    from PIL import Image
    im = Image.open(src).convert('RGB')
    mask = im.convert('L').point(lambda v: 255 if v < 238 else 0)
    box = mask.getbbox()
    if not box:
        return False
    w, h = im.size
    bw, bh = box[2] - box[0], box[3] - box[1]
    if bw >= .9 * w and bh >= .9 * h:
        return False
    pad = int(.05 * max(bw, bh))
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad))
    im.crop(box).save(dst, quality=90)
    CROPPED.append(name + '-c.jpg')
    return True


TIGHT = {'dancer': 'dancer-t.jpg', 'robot': 'robot-2.jpg', 'strong': 'strong-2.jpg', 'girl': 'girl-t.jpg', 'queen': 'queen-t.jpg', 'trunk': 'trunk-t.jpg'}   # щільніший кадр: інакше фігура виглядає дрібною


def art(name):
    if name in TIGHT and os.path.exists(os.path.join(ART, TIGHT[name])):
        return TIGHT[name]
    if name.endswith('-c') or name in NOCROP:
        return name + '.jpg'
    if not os.path.exists(os.path.join(ART, name + '.jpg')) and os.path.exists(os.path.join(ART, name + '-c.jpg')):
        return name + '-c.jpg'
    if _crop(name):
        return name + '-c.jpg'
    return name + '.jpg'


def tall(fname):
    """Висока вузька картинка (ширина < 0.72 висоти) — отримує клас tall і більшу рамку."""
    try:
        from PIL import Image
        w, h = Image.open(os.path.join(ART, fname)).size
        return w < .72 * h
    except Exception:
        return False


def img(name, cls='', mult=1):
    f = art(name)
    if tall(f):
        cls = (cls + ' tall').strip()
    return ''.join('<img%s src="../img/art/%s" alt="">' % (' class="%s"' % cls if cls else '', f) for _ in range(mult))


def en(t):
    return '<span lang="en">%s</span>' % esc(t)


def say(text):
    return '<button class="say" aria-label="Послухати" data-say="%s">🔊</button>' % esc(text)


SAID = []


def sayb(text):
    SAID.append(text)
    return say(text)


def pics(*specs):
    """'monkey*3' — три однакові; 'boy:he' — картинка з підписом he; 'radio@thing' — менша «річ»."""
    out = []
    for s in specs:
        cap = None
        thing = False
        if '@' in s:
            s, _ = s.split('@')
            thing = True
        if ':' in s:
            s, cap = s.split(':')
        mult = 1
        if '*' in s:
            s, m = s.split('*')
            mult = int(m)
        cls = 'icon art thing' if thing else 'icon art'
        if cap:
            out.append('<figure>%s<figcaption lang="en">%s</figcaption></figure>' % (img(s, cls), cap))
        else:
            out.append(img(s, cls, mult))
    return '<div class="pics">%s</div>' % ''.join(out)


WARN = []


def why(text, suffix=SUFFIX):
    full = len(text + suffix)
    assert full <= MAX_FULL, 'підказка задовга (%d > %d): %s' % (full, MAX_FULL, text + suffix)
    return text


# ───────────────────────── слова ─────────────────────────
# en: (українською, картинка)
WORDS = {
    # блок 1
    'elephant': ('слон', 'elephant'), 'insect': ('комаха', 'insect'), 'apple': ('яблуко', 'apple'),
    'umbrella': ('парасоля', 'umbrella'), 'octopus': ('восьминіг', 'octopus'), 'tiger': ('тигр', 'tiger'),
    'monkey': ('мавпа', 'monkey'), 'duck': ('качка', 'duck'), 'frog': ('жаба', 'frog'),
    'butterfly': ('метелик', 'butterfly'), 'pen': ('ручка', 'pen-b'), 'pencil': ('олівець', 'pencil'),
    'rubber': ('гумка', 'rubber'), 'book': ('книжка', 'book'), 'bag': ('сумка', 'bag'),
    'crayon': ('кольорова крейда', 'crayon-wax'),
    # блок 2
    'mum': ('мама', 'mum'), 'dad': ('тато', 'dad'), 'brother': ('брат', 'brother'), 'sister': ('сестра', 'sister'),
    'grandma': ('бабуся', 'grandma'), 'grandpa': ('дідусь', 'grandpa'), 'baby': ('малюк', 'baby'),
    'boy': ('хлопчик', 'boy'), 'girl': ('дівчинка', 'girl'), 'friend': ('друг, подруга', 'friend-girl'),
    'teacher': ('вчителька', 'teacher'), 'king': ('король', 'king'), 'queen': ('королева', 'queen'),
    'pirate': ('пірат', 'pirate'), 'clown': ('клоун', 'clown'), 'cowboy': ('ковбой', 'cowboy'),
    'dancer': ('танцівниця', 'dancer'),
    # блок 3
    'happy': ('щасливий', 'happy'), 'sad': ('сумний', 'sad'), 'big': ('великий', 'big-bear'),
    'small': ('маленький', 'small-mouse'), 'old': ('старий', 'old-car'), 'new': ('новий', 'new-ball'),
    'slow': ('повільний', 'slow'), 'fast': ('швидкий', 'fast'), 'long': ('довгий', 'long-pencil'),
    'short': ('короткий', 'short-stub2'), 'strong': ('сильний', 'strong-2'), 'funny': ('кумедний', 'funny-2'),
    # блок 4
    'ball': ("м'яч", 'ball'), 'doll': ('лялька', 'doll'), 'car': ('машина', 'car'), 'kite': ('повітряний змій', 'kite'),
    'bike': ('велосипед', 'bike'), 'train': ('потяг', 'train'), 'robot': ('робот', 'robot-2'), 'radio': ('радіо', 'radio'),
    'computer game': ("комп'ютерна гра", 'computer-game'), 'rollerblades': ('ролики', 'rollerblades-pair'),
    'prize': ('приз', 'prize'),
    # блок 5
    'head': ('голова', 'head'), 'body': ('тіло', 'body-whole'), 'arm': ('рука', 'arm'), 'hand': ('кисть руки', 'hand'),
    'leg': ('нога', 'leg'), 'feet': ('ступні', 'feet'), 'wing': ('крило', 'wing'), 'ear': ('вухо', 'ear'), 'ears': ('вуха', 'ears'),
    'eye': ('око', 'eye'), 'nose': ('ніс', 'nose'), 'mouth': ('рот', 'mouth'), 'hair': ('волосся', 'hair-back'),
    'trunk': ('хобот', 'trunk'),
}
ua = lambda w: WORDS[w][0]
pic = lambda w: WORDS[w][1]
PRON = {'my': 'I', 'your': 'you', 'his': 'he', 'her': 'she', 'its': 'it', 'our': 'we', 'their': 'they'}
PRON_UA = {'my': 'мій', 'your': 'твій', 'his': 'його', 'her': 'її', 'its': 'його, її (тварина, річ)', 'our': 'наш', 'their': 'їхній'}


# ───────────────────────── картки-завдання ─────────────────────────
def choice_btn(c, sample=False):
    cls = 'choice' + (' pick' if c.get('img') else '') + (' right' if sample and c.get('ok') else '')
    attrs = ' disabled' if sample else ''
    if not sample:
        if c.get('ok'):
            attrs += ' data-ok'
        else:
            attrs += ' data-why="%s"' % esc(why(c['why']))
    if c.get('img'):
        f = art(c['img'])
        return '<button class="%s"%s aria-label="картинка"><img%s src="../img/art/%s" alt=""></button>' % (cls, attrs, ' class="tall"' if tall(f) else '', f)
    lang = ' lang="en"' if c.get('en', True) else ''
    return '<button class="%s"%s%s>%s</button>' % (cls, attrs, lang, esc(c['t']))


def qcard(ask, choices, pics_html='', res='Так!', sample=False, gap=False, ask_en=False, extra=''):
    """Картка з вибором. choices: [{'t'|'img', 'ok', 'why'}]."""
    cls = 'card q' + (' sample' if sample else '') + (' gapq' if gap else '')
    tag = '<span class="tag">Зразок</span>' if sample else ''
    lang = 'en' if ask_en else 'uk'
    result = '<div class="result ok">✅ %s</div>' % esc(res) if sample else '<div class="result"></div>'
    data = '' if sample else ' data-res="%s"' % esc(res)
    return ('<div class="%s"%s>%s<div class="ask" lang="%s">%s</div>%s<div class="choices">%s</div>%s</div>'
            % (cls, data, tag, lang, ask, pics_html, ''.join(choice_btn(c, sample) for c in choices), result))


def quiz(cards):
    return '<div class="quiz">%s<p class="score"></p></div>' % ''.join(cards)


def gapq_text(text, filled=None):
    """'He ___ my dad.' -> речення з пропуском; filled — слово, яким пропуск уже заповнено (зразок)."""
    inner = esc(filled) if filled else '&nbsp;'
    return esc(text).replace('___', '<span class="gap">%s</span>' % inner)


def task(title, hint, cards):
    return '<h2>%s</h2><p>%s</p>%s' % (esc(title), esc(hint), quiz(cards))


# ───────────── словникові завдання (картинка ↔ слово) ─────────────
def t_w2p(target, others, sample=False):
    chs = [{'img': pic(target), 'ok': True}] + [
        {'img': pic(o), 'why': 'Тут — %s (%s). А %s — це %s.' % (ua(o), o, target, ua(target))} for o in others]
    chs = shuffled(chs, target)
    ask = '<b lang="en">%s</b>%s' % (esc(target), '' if sample else sayb_inline(target))
    return qcard(ask, chs, res='Так!', sample=sample).replace('class="ask" lang="uk"', 'class="ask word" lang="uk"')


def sayb_inline(w):
    return sayb(w)


def pic_why(o, target):
    t = '%s — це %s. А на картинці — %s.' % (o, ua(o), ua(target))
    return t if len(t + SUFFIX) <= MAX_FULL else '%s — це %s. А тут — %s.' % (o, ua(o), ua(target))


def t_p2w(target, others, sample=False):
    chs = [{'t': target, 'ok': True}] + [
        {'t': o, 'why': pic_why(o, target)} for o in others]
    chs = shuffled(chs, target)
    return qcard('Що на картинці?', chs, pics_html=pics(pic(target)), sample=sample)


def t_u2e(target, others, sample=False):
    chs = [{'t': target, 'ok': True}] + [
        {'t': o, 'why': '%s — це %s. Тобі треба «%s».' % (o, ua(o), ua(target))} for o in others]
    chs = shuffled(chs, target)
    return qcard('Як буде англійською: <b>%s</b>?' % esc(ua(target)), chs, sample=sample)


def shuffled(chs, seed):
    out = chs[:]
    r = random.Random(seed)
    for _ in range(5):
        r.shuffle(out)
        if not out[0].get('ok') or len(out) < 3:
            break
    return out


def t_unscramble(word, sample=False):
    letters = list(word.replace(' ', ''))
    r = random.Random(word)
    mixed = letters[:]
    for _ in range(20):
        r.shuffle(mixed)
        if mixed != letters:
            break
    slots = ''.join('<span class="slot%s">%s</span>' % (' filled' if sample else '', letters[i] if sample else '') for i in range(len(letters)))
    tray = ''.join('<button class="ltr"%s>%s</button>' % (' disabled' if sample else '', esc(l)) for l in mixed)
    cls = 'card q unq' + (' sample' if sample else '')
    tag = '<span class="tag">Зразок</span>' if sample else ''
    data = '' if sample else ' data-word="%s" data-ua="%s" data-res="Так!"' % (esc(word), esc(ua(word)))
    result = '<div class="result ok">✅ Так!</div>' if sample else '<div class="result"></div>'
    hear = '' if sample else sayb(word)
    return ('<div class="%s"%s>%s<div class="ask" lang="uk">Збери слово %s</div>%s<div class="slots" lang="en">%s</div>'
            '<div class="letters" lang="en">%s</div>%s</div>' % (cls, data, tag, hear, pics(pic(word)), slots, tray, result))


# ───────────── граматичні картки ─────────────
def rule_card(pic_specs, form, notes, examples):
    """examples: [(EN, UA)]"""
    ex = ''.join('<div class="exline"><div><div class="en" lang="en">%s</div><div class="ua">%s</div></div>%s</div>'
                 % (esc(e), esc(u), sayb(e)) for e, u in examples)
    note = '<p class="fnote">%s</p>' % notes if notes else ''
    body = '<div class="fbody"><div class="fform">%s</div>%s%s</div>' % (form, note, ex)
    pic_html = '<div class="fpics">%s</div>' % ''.join(pic_specs) if pic_specs else ''
    return '<div class="card fcard%s">%s%s</div>' % (' many' if len(pic_specs) > 1 else '', pic_html, body)


def P(name, mult=1):
    return img(name, '', mult)


def form(en_part, bold, ua_gloss):
    return '<span lang="en">%s <b>%s</b></span><small lang="uk">%s</small>' % (esc(en_part), esc(bold), esc(ua_gloss))


def form_uk(en_part, bold_uk, ua_gloss):
    return '<span lang="en">%s</span> <b>%s</b><small lang="uk">%s</small>' % (esc(en_part), esc(bold_uk), esc(ua_gloss))


def table_card(title, pron_pic, rows, note=''):
    ex = ''.join('<div class="exline"><div class="apron" lang="en">%s</div><div><div class="en" lang="en">%s</div><div class="ua">%s</div></div>%s</div>'
                 % (esc(p), esc(e), esc(u), sayb(e)) for p, e, u in rows)
    return '<div class="card atab"><h3 class="fhead">%s</h3>%s%s</div>' % (title, ('<p class="fnote">%s</p>' % note) if note else '', ex)


def swap_card(pic_specs, left, right, example, ua_ex, note):
    chips = lambda parts: ''.join('<span class="chip %s" lang="en">%s</span>' % (c, esc(t)) for t, c in parts)
    body = ('<div class="fbody"><div class="swap">%s</div><div class="swap"><span class="arrow">⇒</span>%s</div><p class="fnote">%s</p>'
            '<div class="exline"><div><div class="en" lang="en">%s</div><div class="ua">%s</div></div>%s</div></div>'
            % (chips(left), chips(right), note, esc(example), esc(ua_ex), sayb(example)))
    return '<div class="card fcard"><div class="fpics">%s</div>%s</div>' % (''.join(pic_specs), body)


# ───────────── письмо: склади речення → перепиши в зошит → напиши своє ─────────────
END_MARKS = '.?!'


def sent_text(s):
    """Речення разом із розділовим знаком у кінці (знак друкований, не плитка)."""
    return ' '.join(s['t']) + s['end']


def sb_why(s, pos, tile):
    """Пояснення саме цієї помилки: яку плитку вибрали на якому місці (з урахуванням, що вже складено)."""
    toks = s['t']
    h = s.get('hints', {}).get(pos)
    if pos == 0 and not tile[0].isupper():
        return 'Речення починається з великої літери.'
    if tile == s['dis']:
        ds = s['dslot']
        if pos == ds:
            return s['dwhy']
        if pos > ds:
            return '«%s» уже є. %s' % (toks[ds], h or 'Тепер — наступне слово.')
        # слово зайве: його немає в реченні, тож «місце далі» — неправда
        return '%s «%s» тут не підходить.' % (h or 'Тут потрібне інше слово.', tile)
    if h and tile in toks[pos + 1:]:
        return '%s Слово «%s» — далі.' % (h, tile)
    return h if h else 'Після «%s» тут не «%s».' % (toks[pos - 1], tile)


def slot_style(s):
    """Усі порожні слоти одної ширини: не менше за найдовшу плитку й за 64px, щоб слот не підказував слово."""
    n = max(len(t) for t in s['t'] + [s['dis']])
    return ' style="--sw:max(64px,calc(%d*.72em + 24px))"' % n


def built_line(s, sample):
    """Слоти-слова; розділовий знак надрукований одразу після останнього слоту й не розривається з ним."""
    toks = s['t']
    slot = lambda t: '<span class="bslot%s" lang="en"%s>%s</span>' % (' filled' if sample else '', '' if sample else ' aria-hidden="true"', esc(t))
    mark = '<span class="bpunct" lang="en">%s</span>' % esc(s['end']) if s['end'] else ''
    return ''.join(slot(t) for t in toks[:-1]) + '<span class="bend">%s%s</span>' % (slot(toks[-1]), mark)


def sbuild(s, sample=False):
    toks = s['t']
    txt = sent_text(s)
    tiles = toks + [s['dis']]
    assert len(set(tiles)) == len(tiles), tiles
    assert not any(re.fullmatch('[%s,]+' % re.escape(END_MARKS), t) for t in tiles), 'плитка з розділовим знаком: %s' % tiles
    mixed = tiles[:]
    r = random.Random(txt)
    for _ in range(30):
        r.shuffle(mixed)
        if mixed[:len(toks)] != toks and mixed[0] != toks[0]:
            break
    slots = built_line(s, sample)
    prompt = '<p class="bprompt" lang="en">%s</p>' % esc(s['prompt']) if s.get('prompt') else ''
    ask = 'Дай відповідь на питання' if s.get('prompt') else 'Склади речення'
    tag = '<span class="tag">Зразок</span>' if sample else ''
    if sample:
        return ('<div class="card sb sample">%s<div class="ask" lang="uk">%s</div>%s%s<div class="built" lang="en"%s>%s</div>'
                '<div class="result ok">✅ Так!</div></div>' % (tag, ask, prompt, pics(*s['pics']), slot_style(s), slots))
    SAID.append(txt)
    why_map = {str(p): {t: why(sb_why(s, p, t), SB_SUFFIX) for t in tiles if t != toks[p]} for p in range(len(toks))}
    pool = ''.join('<button class="tile btile" type="button" lang="en">%s</button>' % esc(t) for t in mixed)
    say_b = '<button class="say bsay" type="button" aria-label="Послухати" data-say="%s">🔊</button>' % esc(txt)
    return ('<div class="card sb" data-units="1" data-res="Так!" data-tokens="%s" data-why="%s">'
            '<div class="ask" lang="uk">%s%s</div>%s%s<div class="built" lang="en"%s>%s</div>'
            '<div class="pool" lang="en">%s</div><div class="result"></div></div>'
            % (esc(json.dumps(toks, ensure_ascii=False)), esc(json.dumps(why_map, ensure_ascii=False)),
               ask, say_b, prompt, pics(*s['pics']), slot_style(s), slots, pool))


def notebook_sample(lines):
    """Зразок для «Напиши своє»: кожне речення на своїй лінійці зошита, шрифт Andika (a і g як рукописні)."""
    rows = ''.join('<p class="nl" lang="en">%s</p>' % ' '.join('<span class="nlp">%s</span>' % esc(x)
                                                              for x in re.split(r'(?<=[.?!]) (?=[A-Z])', line)) for line in lines)
    return '<div class="sample wsample"><span class="tag">Зразок</span><div class="nbook">%s</div></div>' % rows


def writing(num, sample, sents, own):
    """Три кроки письма на день «Граматика»: 1) склади речення, 2) перепиши в зошит, 3) напиши своє.
    own: instr (інструкція саме цього дня), lines (зразок, по реченню в рядку), note, bank."""
    step = lambda n, t: '<h3 class="wstep"><span class="wn">%d</span>%s</h3>' % (n, esc(t))
    h = '<h2>Завдання %d. Письмо: склади, перепиши, напиши своє</h2>' % num
    h += ('<p>Тут три кроки: складаєш речення на екрані, переписуєш їх у зошит і пишеш свої. '
          'Потрібен зошит <b>у лінію</b>, не робочий зошит Fly High.</p>')
    h += step(1, 'Склади речення')
    h += '<p>Натискай слова по порядку або перетягуй їх на лінію. Одне слово зайве.</p>'
    h += '<div class="sbs">%s%s</div>' % (sbuild(sample, True), ''.join(sbuild(s) for s in sents))
    h += step(2, 'Перепиши в зошит')
    endp = 'крапку чи знак питання' if any(sent_text(x).endswith('?') for x in sents) else 'крапку'
    h += ('<div class="card wr copy"><p>Перепиши в зошит усі три речення, коли їх складеш. Пиши з великої літери, '
          'у кінці став ' + endp + '.</p><ol class="copyl" lang="en">%s</ol></div>'
          % ''.join('<li data-i="%d">%s</li>' % (i, esc(sent_text(s))) for i, s in enumerate(sents)))
    h += step(3, 'Напиши своє')
    groups = own['bank'] if isinstance(own['bank'][0], list) else [own['bank']]   # група = свій рядок
    figs = '<i class="bbr" aria-hidden="true"></i>'.join(
        ''.join('<figure>%s<figcaption lang="en">%s</figcaption></figure>' % (img(pic(w), 'icon art'), esc(w)) for w in g) for g in groups)
    note = '<p class="wnote">%s</p>' % esc(own['note']) if own.get('note') else ''
    h += ('<div class="card wr wown" data-units="1" data-q="%d"><p class="winstr">%s</p>%s%s<div class="bank">%s</div>'
          '<button class="wdone" type="button">Я написав(-ла) ✓</button><p class="wres"></p></div>'
          % (1 if '?' in ''.join(own['lines']) else 0, esc(own['instr']), notebook_sample(own['lines']), note, figs))
    return h


def task_no(G):
    return ''.join(G).count('<h2>Завдання') + 1


def S(t, pics_, dis, dwhy, hints=None, prompt=None, dslot=1, drole=''):
    """t — слова речення; кінцевий . чи ? лишається в рядку надрукованим, плиткою не стає."""
    end = t[-1] if t[-1] in END_MARKS else ''
    return dict(t=t[:-1] if end else t, end=end, pics=pics_, dis=dis, dwhy=dwhy, hints=hints or {}, prompt=prompt, dslot=dslot, drole=drole)


def dictionary(words):
    tiles = []
    for w in words:
        tiles.append('<div class="card wt"><img class="wp" src="../img/art/%s" alt=""><div class="wrow"><b lang="en">%s</b>%s</div>'
                     '<div class="wu">%s</div></div>' % (art(pic(w)), esc(w), sayb(w), esc(ua(w))))
    return '<div class="dict%s">%s</div>' % (' few' if len(words) < 12 else '', ''.join(tiles))


def game_memory(words):
    data = json.dumps([{'en': w, 'ua': ua(w), 'img': '../img/art/' + art(pic(w))} for w in words], ensure_ascii=False)
    return ('<div class="card game" data-game="memory" data-units="%d" data-words="%s">'
            '<h3 class="gtitle">🧠 Гра «Пам\'ять»</h3>'
            '<p class="ghow">Відкривай по дві картки: слово і його картинка — це пара. Якщо забув, натисни «Показати всі».</p>'
            '<div class="gtop"><button class="peekall" type="button">👀 Показати всі</button><span class="moves">Спроб: 0</span></div>'
            '<div class="grid"></div><p class="gmsg"></p><div class="party"><span class="ptext"></span></div></div>'
            % (len(words), esc(data)))


# Картинки, які семирічка може назвати одним словом (дівчинка в рожевій сукні — girl, dancer, queen чи sister?).
# Їх ніколи немає в одному раунді «Кульок». Групи складено, дивлячись на самі картинки (img/art/*-c.jpg).
CONFUSE = [
    {'girl', 'friend', 'sister', 'dancer', 'queen'},   # дівчатка; королева — дівчинка в короні й рожевій сукні
    {'boy', 'brother', 'cowboy'},                      # хлопчики; ковбой — хлопчик у капелюсі
    {'mum', 'teacher'}, {'mum', 'sister'},                                # дорослі жінки, обидві усміхаються
    {'grandma', 'grandpa'}, {'grandpa', 'king'},       # літні люди з сивим волоссям і бородою чи вусами
    {'car', 'train'},                                  # червоні машини на колесах
    {'radio', 'computer game'},                        # маленькі коробочки з кнопками
]
BALLOONS_PER_ROUND = 4


def balloon_groups(words):
    return [sorted(g & set(words)) for g in CONFUSE if len(g & set(words)) > 1]


def assert_balloon_rounds_possible(words):
    """Для кожного слова-цілі є BALLOONS_PER_ROUND - 1 інших слів, що не плутаються з ним і між собою."""
    import itertools
    bad = lambda a, b: any(a in g and b in g for g in CONFUSE)
    for t in words:
        free = [w for w in words if w != t and not bad(t, w)]
        ok = any(all(not bad(x, y) for x, y in itertools.combinations(c, 2))
                 for c in itertools.combinations(free, BALLOONS_PER_ROUND - 1))
        assert ok, 'у «Кульках» для «%s» не набрати раунд без схожих картинок' % t


def game_balloons(words, rounds=8):
    assert_balloon_rounds_possible(words)
    data = json.dumps([{'en': w, 'ua': ua(w), 'img': '../img/art/' + art(pic(w))} for w in words], ensure_ascii=False)
    return ('<div class="card game" data-game="balloons" data-units="%d" data-words="%s" data-confuse="%s">'
            '<h3 class="gtitle">🎈 Гра «Кульки»</h3>'
            '<p class="ghow">Натисни «Грати», послухай слово і лопни кульку з цією картинкою. Можна слухати ще раз.</p>'
            '<div class="gtop"><button class="gbtn go gstart" type="button">▶ Грати</button>'
            '<button class="gbtn greplay" type="button">🔊 Слово ще раз</button><span class="gstat">Лопнуто: 0 з %d</span></div>'
            '<div class="sky"></div><p class="gmsg"></p></div>'
            % (rounds, esc(data), esc(json.dumps(balloon_groups(words), ensure_ascii=False)), rounds))


# ───────────────────────── блоки ─────────────────────────
def a_an_why(word, an):
    if an:
        return why('%s починається з голосного звука (%s) — тому an.' % (word, word[0]))
    return why('%s починається з приголосного звука (%s) — тому a.' % (word, word[0]))


def gap_item(text, right, wrongs, pic_html, res='Так!', sample=False, ask_en=True):
    """Пропуск у реченні: right — слово; wrongs: [(слово, пояснення)]."""
    chs = [{'t': right, 'ok': True}] + [{'t': w, 'why': y} for w, y in wrongs]
    chs = shuffled(chs, text)
    return qcard(gapq_text(text, right if sample else None), chs, pics_html=pic_html, res=res, sample=sample, gap=True, ask_en=ask_en)


def sent_item(ask, right, wrongs, pic_html, res='Так!', sample=False, ask_en=None):
    if ask_en is None:
        ask_en = not re.search('[а-яіїєґ]', ask, re.I)
    chs = [{'t': right, 'ok': True}] + [{'t': w, 'why': y} for w, y in wrongs]
    chs = shuffled(chs, ask + right)
    return qcard(esc(ask), chs, pics_html=pic_html, res=res, sample=sample, ask_en=ask_en)


def build_block1():
    words = ['elephant', 'insect', 'apple', 'umbrella', 'octopus', 'tiger', 'monkey', 'duck', 'frog', 'butterfly',
             'pen', 'pencil', 'rubber', 'book', 'bag', 'crayon']
    wtasks = [
        task('Завдання 1. Слово — картинка', 'Прочитай слово і натисни потрібну картинку.',
             [t_w2p('butterfly', ['pencil', 'apple'], True), t_w2p('umbrella', ['apple', 'bag']),
              t_w2p('octopus', ['frog', 'insect']), t_w2p('tiger', ['monkey', 'duck'])]),
        task('Завдання 2. Картинка — слово', 'Подивись на картинку і вибери слово.',
             [t_p2w('apple', ['tiger', 'umbrella'], True), t_p2w('elephant', ['pencil', 'butterfly']),
              t_p2w('rubber', ['pen', 'book']), t_p2w('crayon', ['bag', 'apple'])]),
        task('Завдання 3. Переклад', 'Прочитай українське слово і вибери англійське.',
             [t_u2e('duck', ['frog', 'tiger'], True), t_u2e('frog', ['duck', 'monkey']),
              t_u2e('butterfly', ['insect', 'umbrella']), t_u2e('book', ['bag', 'pen'])]),
        task('Завдання 4. Збери слово', 'Натискай літери по порядку, щоб скласти слово.',
             [t_unscramble('frog', True), t_unscramble('apple'), t_unscramble('tiger'), t_unscramble('duck')]),
    ]
    G = []
    G.append('<h2>Коли a, а коли an?</h2><div class="fcards">%s</div>' % ''.join([
        rule_card([P('pen-b')], form_uk('a +', 'приголосний звук', 'a — перед словом, яке починається з приголосного звука: p, t, m, d…'),
                  '', [("It's a pen.", 'Це ручка.'), ("It's a tiger.", 'Це тигр.')]),
        rule_card([P('apple')], form_uk('an +', 'a, e, i, o, u', 'an — перед словом, яке починається з голосного звука: a, e, i, o, u'),
                  'Запам\'ятай: <span lang="en">an apple · an elephant · an insect · an octopus · an umbrella</span>',
                  [("It's an apple.", 'Це яблуко.'), ("It's an elephant.", 'Це слон.')]),
        rule_card([P('pens-b')], form("They're", '…s', 'Коли речей багато — They\'re і в слові на кінці -s'),
                  '', [("They're pens.", 'Це ручки.'), ("They're monkeys.", 'Це мавпи.')]),
        rule_card([P('pencil')], form("What's this?", '→ It\'s a / an …', 'Що це? (одна річ)'),
                  '', [("What's this? It's a pencil.", 'Що це? Це олівець.')]),
        rule_card([P('ducks-2')], form('What are they?', "→ They're …s", 'Що це? (кілька речей)'),
                  '', [("What are they? They're ducks.", 'Що це? Це качки.')]),
    ]))
    G.append(task('Завдання 1. a чи an?', 'Подивись на картинку і вибери a або an.', [
        gap_item('___ insect', 'an', [('a', a_an_why('insect', True))], pics('insect'), sample=True),
        gap_item('___ pen', 'a', [('an', a_an_why('pen', False))], pics('pen-b')),
        gap_item('___ umbrella', 'an', [('a', a_an_why('umbrella', True))], pics('umbrella')),
        gap_item('___ tiger', 'a', [('an', a_an_why('tiger', False))], pics('tiger')),
        gap_item('___ octopus', 'an', [('a', a_an_why('octopus', True))], pics('octopus')),
    ]))
    G.append(task("Завдання 2. It's чи They're?", 'Скільки речей на картинці? Вибери слово в пропуск.', [
        gap_item("___ a book.", "It's", [("They're", why('Книжка одна. Коли річ одна — It\'s.'))], pics('book'), sample=True),
        gap_item("___ a frog.", "It's", [("They're", why('Жаба одна. Коли річ одна — It\'s.'))], pics('frog')),
        gap_item("___ two ducks.", "They're", [("It's", why('Качок дві! Коли їх багато — They\'re …s.'))], pics('ducks-2')),
        gap_item("___ an elephant.", "It's", [("They're", why('Слон один. Коли річ одна — It\'s.'))], pics('elephant')),
        gap_item("___ three monkeys.", "They're", [("It's", why('Мавп три! Коли їх багато — They\'re …s.'))], pics('monkey*3')),
    ]))
    G.append(task('Завдання 3. Що це?', 'Прочитай питання, подивись на картинку і вибери відповідь.', [
        sent_item("What's this?", "It's a bag.", [("It's an bag.", why('bag починається з приголосного звука (b) — тому a.')),
                                                    ("They're bags.", why('Сумка одна. Для однієї речі — It\'s.'))], pics('bag'), sample=True),
        sent_item("What's this?", "It's an umbrella.", [("It's a umbrella.", a_an_why('umbrella', True).replace('тому an', 'тому an')),
                                                        ("They're umbrellas.", why('Парасоля одна. Для однієї речі — It\'s.'))], pics('umbrella')),
        sent_item("What are they?", "They're monkeys.", [("It's a monkey.", why('Мавп дві! Коли їх багато — They\'re …s.')),
                                                          ("They're a monkey.", why('They\'re — для багатьох: потрібно monkeys.'))], pics('monkey*2')),
        sent_item("What's this?", "It's an octopus.", [("It's a octopus.", a_an_why('octopus', True)),
                                                       ("They're octopus.", why('Восьминіг один. Для однієї речі — It\'s.'))], pics('octopus')),
        sent_item("What are they?", "They're crayons.", [("It's a crayon.", why('Їх три! Коли їх багато — They\'re …s.')),
                                                         ("They're a crayon.", why('They\'re — для багатьох: потрібно crayons.'))], pics('crayon-wax*3')),
    ]))
    G.append(writing(
        task_no(G),
        S(["It's", 'an', 'apple', '.'], ['apple'], 'a', a_an_why('apple', True), {1: 'Тут — a або an.', 2: 'Тепер — слово з картинки.'}, dslot=1, drole='це артикль'),
        [S(["It's", 'an', 'octopus', '.'], ['octopus'], 'a', a_an_why('octopus', True), {1: 'Тут — a або an.', 2: 'Тепер — слово з картинки.'}, dslot=1, drole='це артикль'),
         S(["They're", 'ducks', '.'], ['ducks-2'], 'a', why('Качок дві, а «a» — для однієї. Тут: They\'re ducks.'), {1: 'Тут — слово з -s: качок дві.'}, dslot=1, drole='це артикль'),
         S(["It's", 'a', 'frog', '.'], ['frog'], 'an', a_an_why('frog', False), {1: 'Тут — a або an.', 2: 'Тепер — слово з картинки.'}, dslot=1, drole='це артикль')],
        dict(instr='Подивись на свої речі вдома. Напиши два речення, як у зразку, — про свої речі.',
             lines=["It's a book.", "They're pencils."],
             note='Одна річ — a чи an. Кілька речей — додай -s: pencils.',
             bank=['book', 'pencil', 'bag', 'pen', 'umbrella', 'apple', 'rubber', 'crayon'])))
    return dict(n=1, emoji='🍎', title="a / an · It's / They're", short='a / an', item='apple', words=words, wtasks=wtasks,
                game=game_memory(['elephant', 'apple', 'umbrella', 'octopus', 'monkey', 'insect']), gtasks=G)


def am_why(p):
    return {'I': 'З I завжди am: I am.', 'you': 'З you завжди are: you are.', 'he': 'he — одна людина → is.',
            'she': 'she — одна людина → is.', 'it': 'it — одна тварина чи річ → is.', 'we': 'we — «ми», нас багато → are.',
            'they': 'they — «вони», їх багато → are.'}[p]


def am_item(text, p, right, pic_name, sample=False):
    wr = [(w, why(am_why(p))) for w in ('am', 'is', 'are') if w != right]
    return gap_item(text, right, wr, pics(pic_name), sample=sample)


def build_block2():
    words = ['mum', 'dad', 'brother', 'sister', 'grandma', 'grandpa', 'baby', 'boy', 'girl', 'friend', 'teacher', 'king',
             'queen', 'pirate', 'clown', 'cowboy', 'dancer']
    wtasks = [
        task('Завдання 1. Слово — картинка', 'Прочитай слово і натисни потрібну картинку.',
             [t_w2p('clown', ['dancer', 'grandma'], True), t_w2p('queen', ['king', 'clown']),
              t_w2p('grandpa', ['dad', 'teacher']), t_w2p('baby', ['pirate', 'cowboy'])]),
        task('Завдання 2. Картинка — слово', 'Подивись на картинку і вибери слово.',
             [t_p2w('girl', ['grandpa', 'clown'], True), t_p2w('pirate', ['cowboy', 'clown']),
              t_p2w('mum', ['grandma', 'brother']), t_p2w('dancer', ['queen', 'teacher'])]),
        task('Завдання 3. Переклад', 'Прочитай українське слово і вибери англійське.',
             [t_u2e('queen', ['dad', 'baby'], True), t_u2e('grandpa', ['grandma', 'brother']),
              t_u2e('teacher', ['clown', 'sister']), t_u2e('cowboy', ['pirate', 'king'])]),
        task('Завдання 4. Збери слово', 'Натискай літери по порядку, щоб скласти слово.',
             [t_unscramble('baby', True), t_unscramble('king'), t_unscramble('girl'), t_unscramble('clown')]),
    ]
    G = []
    cards = [
        rule_card([P('me')], form('I →', 'am', 'я — є'), "I'm = I am · I'm not = I am not",
                  [("I'm happy.", 'Я щасливий.'), ("I'm not a baby.", 'Я не малюк.')]),
        rule_card([P('you')], form('you →', 'are', 'ти (ви) — є'), "you're = you are · you aren't = you are not",
                  [("You're my friend.", 'Ти мій друг.'), ("You aren't a clown.", 'Ти не клоун.')]),
        rule_card([P('boy')], form('he →', 'is', 'він — є'), "he's = he is · he isn't = he is not",
                  [("He's a king.", 'Він король.'), ("He isn't sad.", 'Він не сумний.')]),
        rule_card([P('girl')], form('she →', 'is', 'вона — є'), "she's = she is · she isn't = she is not",
                  [("She's a queen.", 'Вона королева.'), ("She isn't a pirate.", 'Вона не піратка.')]),
        rule_card([P('cat')], form('it →', 'is', 'воно (тварина, річ) — є'), "it's = it is · it isn't = it is not",
                  [("It's a frog.", 'Це жаба.'), ("It isn't a dog.", 'Це не собака.')]),
        rule_card([P('we')], form('we →', 'are', 'ми — є'), "we're = we are · we aren't = we are not",
                  [("We're friends.", 'Ми друзі.'), ("We aren't pirates.", 'Ми не пірати.')]),
        rule_card([P('children')], form('they →', 'are', 'вони — є'), "they're = they are · they aren't = they are not",
                  [("They're pirates.", 'Вони пірати.'), ("They aren't kings.", 'Вони не королі.')]),
    ]
    G.append('<h2>Коли am, is чи are?</h2><p>Англійське «є» змінюється разом зі словом перед ним.</p><div class="fcards">%s</div>' % ''.join(cards))
    G.append(task('Завдання 1. am, is чи are?', 'Подивись на картинку і вибери слово в пропуск.', [
        am_item('He ___ my dad.', 'he', 'is', 'dad', True),
        am_item('I ___ a boy.', 'I', 'am', 'me'),
        am_item('She ___ my sister.', 'she', 'is', 'sister'),
        am_item('They ___ pirates.', 'they', 'are', 'pirates'),
        am_item('It ___ a frog.', 'it', 'is', 'frog'),
    ]))
    G.append(task('Завдання 2. Яке речення правильне?', 'Подивись на картинку і вибери речення. Потім — пропуски. Якщо на картинці не те, що в реченні, — вибирай isn\'t / am not.', [
        sent_item('Хто це?', 'She is a queen.', [('He is a queen.', why('Королева — це жінка: she («вона»), а не he.')),
                                                 ('She are a queen.', why('she — одна людина → is, не are.'))], pics('queen'), sample=True),
        sent_item('Хто це?', 'They are pirates.', [('They is pirates.', why('they — «вони», їх багато → are, не is.')),
                                                   ('He are pirates.', why('Піратів двоє — це they («вони»), а не he («він»).'))], pics('pirates')),
        sent_item('Хто це?', 'She is my grandma.', [('He is my grandma.', why('Бабуся — це жінка: she («вона»), а не he.')),
                                                    ('She are my grandma.', why('she — одна людина → is, не are.'))], pics('grandma')),
        gap_item('It ___ a dog.', "isn't", [("aren't", why('it — одна тварина → isn\'t, не aren\'t.')),
                                            ('am not', why('am not — лише з I. З it — isn\'t.'))], pics('cat'), sample=True),
        gap_item('He ___ a clown.', "isn't", [("aren't", why('he — одна людина → isn\'t, не aren\'t.')),
                                               ('am not', why('am not — лише з I. З he — isn\'t.'))], pics('cowboy')),
        gap_item('I ___ a baby.', 'am not', [("isn't", why('З I не буває isn\'t: I am not (I\'m not).')),
                                              ("aren't", why('З I не буває aren\'t: I am not (I\'m not).'))], pics('me')),
    ]))
    G.append(writing(
        task_no(G),
        S(['She', 'is', 'a', 'teacher', '.'], ['teacher'], 'am', why('am — лише з I. Для she потрібне is.'), {1: 'Тут — am, is чи are.', 2: 'Спершу a, потім слово.', 3: 'Тепер — слово з картинки.'}, dslot=1, drole='це слово «є»'),
        [S(['He', 'is', 'happy', '.'], ['happy'], 'are', why(am_why('he')), {1: 'Тут — am, is чи are.', 2: 'Тепер — який він.'}, dslot=1, drole='це слово «є»'),
         S(['It', 'is', 'a', 'tiger', '.'], ['tiger'], 'am', why('am — лише з I. Для it потрібне is.'), {1: 'Тут — am, is чи are.', 2: 'Спершу a, потім слово.', 3: 'Тепер — слово з картинки.'}, dslot=1, drole='це слово «є»'),
         S(['They', 'are', 'pirates', '.'], ['pirates'], 'is', why(am_why('they')), {1: 'Тут — am, is чи are.', 2: 'Тепер — хто вони.'}, dslot=1, drole='це слово «є»')],
        dict(instr='Напиши про когось із родини і про себе, як у зразку.',
             lines=['My dad is funny.', 'I am happy.'],
             note='Про одну людину — is. Про себе — am.',
             bank=[['mum', 'dad', 'brother', 'sister', 'grandma', 'grandpa'], ['happy', 'sad', 'strong', 'funny']])))
    return dict(n=2, emoji='👑', title='am · is · are', short='am · is · are', item='crown', words=words, wtasks=wtasks,
                game=game_balloons(words), gtasks=G)


def build_block3():
    words = ['happy', 'sad', 'big', 'small', 'old', 'new', 'slow', 'fast', 'long', 'short', 'strong', 'funny']
    wtasks = [
        task('Завдання 1. Слово — картинка', 'Прочитай слово і натисни потрібну картинку.',
             [t_w2p('funny', ['slow', 'sad'], True), t_w2p('slow', ['fast', 'strong']),
              t_w2p('happy', ['sad', 'slow']), t_w2p('old', ['new', 'sad'])]),
        task('Завдання 2. Картинка — слово', 'Подивись на картинку і вибери слово.',
             [t_p2w('sad', ['happy', 'slow'], True), t_p2w('strong', ['sad', 'slow']),
              t_p2w('fast', ['slow', 'funny']), t_p2w('new', ['old', 'sad'])]),
        task('Завдання 3. Переклад', 'Прочитай українське слово і вибери англійське.',
             [t_u2e('fast', ['slow', 'old'], True), t_u2e('long', ['short', 'big']),
              t_u2e('small', ['big', 'sad']), t_u2e('sad', ['happy', 'slow'])]),
        task('Завдання 4. Збери слово', 'Натискай літери по порядку, щоб скласти слово.',
             [t_unscramble('funny', True), t_unscramble('slow'), t_unscramble('happy'), t_unscramble('short')]),
    ]
    G = []
    cards = [
        swap_card([P('happy')], [('He', 'cp'), ('is', 'cv'), ('happy.', 'cr')], [('Is', 'cv'), ('he', 'cp'), ('happy?', 'cr')],
                  'Is he a boy? Yes, he is.', 'Він хлопчик? Так.',
                  'Щоб спитати, постав is на перше місце: He is → Is he. Те саме з she і it.'),
        swap_card([P('clowns')], [('They', 'cp'), ('are', 'cv'), ('clowns.', 'cr')], [('Are', 'cv'), ('they', 'cp'), ('clowns?', 'cr')],
                  'Are they friends? No, they aren\'t.', 'Вони друзі? Ні.',
                  'З they, we, you — на перше місце ставимо are: They are → Are they.'),
        table_card('Відповідь «Так» — Yes', None, [
            ('I', 'Yes, I am.', 'Так, я.'), ('you', 'Yes, you are.', 'Так, ти.'), ('he', 'Yes, he is.', 'Так, він.'),
            ('she', 'Yes, she is.', 'Так, вона.'), ('it', 'Yes, it is.', 'Так, воно.'), ('we', 'Yes, we are.', 'Так, ми.'),
            ('they', 'Yes, they are.', 'Так, вони.')], 'Відповідай тим самим словом, що в питанні: Is he…? — Yes, he is.'),
        table_card('Відповідь «Ні» — No', None, [
            ('I', "No, I'm not.", 'Ні, я не.'), ('you', "No, you aren't.", 'Ні, ти не.'), ('he', "No, he isn't.", 'Ні, він не.'),
            ('she', "No, she isn't.", 'Ні, вона не.'), ('it', "No, it isn't.", 'Ні, воно не.'), ('we', "No, we aren't.", 'Ні, ми не.'),
            ('they', "No, they aren't.", 'Ні, вони не.')], 'isn\'t = is not · aren\'t = are not'),
    ]
    G.append('<h2>Як спитати і як відповісти?</h2><div class="fcards">%s</div>' % ''.join(cards))
    G.append(task('Завдання 1. Is чи Are?', 'Подивись на картинку і вибери слово на початок питання.', [
        gap_item('___ he a king?', 'Is', [('Are', why('he — одна людина → Is he…?'))], pics('king'), sample=True),
        gap_item('___ they clowns?', 'Are', [('Is', why('they — «вони», їх багато → Are they…?'))], pics('clowns')),
        gap_item('___ she a dancer?', 'Is', [('Are', why('she — одна людина → Is she…?'))], pics('dancer')),
        gap_item('___ they pirates?', 'Are', [('Is', why('they — «вони», їх багато → Are they…?'))], pics('pirates')),
        gap_item('___ he a cowboy?', 'Is', [('Are', why('he — одна людина → Is he…?'))], pics('cowboy')),
    ]))
    G.append(task('Завдання 2. Так чи ні?', 'Прочитай питання, подивись на картинку і вибери відповідь.', [
        sent_item('Is it old?', 'Yes, it is.', [('No, it isn\'t.', why('Подивись: це стара машина → Yes.')),
                                                ('Yes, he is.', why('Машина — це it («воно»), а не he.'))], pics('old-car'), sample=True),
        sent_item('Is he strong?', 'Yes, he is.', [('No, he isn\'t.', why('Подивись: хлопчик показує м\'язи — сильний → Yes.')),
                                                    ('Yes, she is.', why('На картинці хлопчик — he («він»), а не she.'))], pics('strong')),
        sent_item('Is it fast?', "No, it isn't.", [('Yes, it is.', why('Подивись: равлик повільний, а не швидкий → No.')),
                                                    ("No, he isn't.", why('Равлик — це it («воно»), а не he.'))], pics('slow')),
        sent_item('Are they happy?', 'Yes, they are.', [("No, they aren't.", why('Подивись: вони усміхаються — щасливі → Yes.')),
                                                         ('Yes, he is.', why('Їх двоє — це they: Yes, they are.'))], pics('friends')),
        sent_item('Is he happy?', "No, he isn't.", [('Yes, he is.', why('Подивись: хлопчик сумний, а не щасливий → No.')),
                                                     ("No, she isn't.", why('Це хлопчик — he («він»), а не she.'))], pics('sad')),
    ]))
    G.append(writing(
        task_no(G),
        S(['Is', 'she', 'a', 'dancer', '?'], ['dancer'], 'Are', why('she — одна людина → Is she…?'), {1: 'Тепер — хто: he, she чи it.', 2: 'Спершу a, потім слово.', 3: 'Тепер — слово з картинки.'}, dslot=0, drole='це початок питання'),
        [S(['Is', 'he', 'strong', '?'], ['strong'], 'Are', why('he — одна людина → Is he…?'), {1: 'Тепер — хто: he, she чи it.', 2: 'Тепер — який він.'}, dslot=0, drole='це початок питання'),
         S(['Are', 'they', 'friends', '?'], ['friends'], 'Is', why('they — «вони», їх багато → Are they…?'), {1: 'Тепер — хто: they, we чи you.', 2: 'Тепер — хто вони.'}, dslot=0, drole='це початок питання'),
         S(['Yes,', 'it', 'is', '.'], ['robot'], 'are', why('З it не буває are: Yes, it is.'), {1: 'Спершу — хто: it.', 2: 'Тепер is — як у питанні Is it…?'}, prompt='Is it a robot?', dslot=2, drole='це слово «є»')],
        dict(instr='Напиши два питання про своїх рідних і дай відповіді.',
             lines=['Is your dad strong? Yes, he is.', "Is your sister sad? No, she isn't."],
             note='he — тато, брат, дідусь. she — мама, сестра, бабуся.',
             bank=[['mum', 'dad', 'brother', 'sister', 'grandma', 'grandpa'], ['strong', 'funny', 'happy', 'sad']])))
    return dict(n=3, emoji='❓', title='Is he…? · Are they…?', short='Is he…?', item='question', words=words, wtasks=wtasks,
                game=game_memory(['sad', 'slow', 'strong', 'old', 'new', 'big']), gtasks=G)


def poss_why(wrong, right):
    return why('%s — це про %s. А тут власник — %s → %s.' % (wrong, PRON[wrong], PRON[right], right))


def poss_item(owner_spec, thing, right, wrongs, sample=False, thing_name=None):
    text = "It's ___ %s." % thing
    wr = [(w, poss_why(w, right)) for w in wrongs]
    return gap_item(text, right, wr, pics(owner_spec, thing + '@thing'), sample=sample)


def build_block4():
    words = ['ball', 'doll', 'car', 'kite', 'bike', 'train', 'robot', 'radio', 'computer game', 'rollerblades', 'prize']
    wtasks = [
        task('Завдання 1. Слово — картинка', 'Прочитай слово і натисни потрібну картинку.',
             [t_w2p('bike', ['train', 'doll'], True), t_w2p('kite', ['ball', 'radio']),
              t_w2p('train', ['car', 'bike']), t_w2p('prize', ['doll', 'robot'])]),
        task('Завдання 2. Картинка — слово', 'Подивись на картинку і вибери слово.',
             [t_p2w('car', ['kite', 'prize'], True), t_p2w('robot', ['radio', 'computer game']),
              t_p2w('doll', ['ball', 'kite']), t_p2w('rollerblades', ['bike', 'train'])]),
        task('Завдання 3. Переклад', 'Прочитай українське слово і вибери англійське.',
             [t_u2e('train', ['kite', 'doll'], True), t_u2e('bike', ['car', 'train']),
              t_u2e('ball', ['doll', 'prize']), t_u2e('computer game', ['radio', 'robot'])]),
        task('Завдання 4. Збери слово', 'Натискай літери по порядку, щоб скласти слово.',
             [t_unscramble('car', True), t_unscramble('kite'), t_unscramble('doll'), t_unscramble('robot')]),
    ]
    pairs = [('I', 'my', 'me', 'book', "This is my book.", 'Це моя книжка.'),
             ('you', 'your', 'you', 'bag', "This is your bag.", 'Це твоя сумка.'),
             ('he', 'his', 'boy', 'ball', "This is his ball.", 'Це його м\'яч.'),
             ('she', 'her', 'girl', 'doll', "This is her doll.", 'Це її лялька.'),
             ('it', 'its', 'dog', 'ball', "This is its ball.", 'Це його (собаки) м\'яч.'),
             ('we', 'our', 'we', 'car', "This is our car.", 'Це наша машина.'),
             ('they', 'their', 'children', 'kite', "This is their kite.", 'Це їхній повітряний змій.')]
    cards = []
    for p, pos, op, th, ex, exu in pairs:
        cards.append(rule_card([P(op), P(th)], '<span lang="en">%s → <b>%s</b></span><small lang="uk">%s → %s</small>' % (p, pos, p_ua(p), PRON_UA[pos]), '', [(ex, exu)]))
    cards.append(rule_card([P('boy'), P('doll')], '<span lang="en">his / her — <b>за власником</b></span><small lang="uk">Не за річчю! Лялька хлопчика — his doll, машина дівчинки — her car.</small>', '',
                           [("This is his doll.", 'Це його лялька (власник — хлопчик).'), ("This is her car.", 'Це її машина (власниця — дівчинка).')]))
    G = []
    G.append('<h2>Чий? Чия? Чиє?</h2><p>Для кожного «хто» є своє слово.</p><div class="fcards">%s</div>' % ''.join(cards))
    houses = [('my', 'I', 'me'), ('his', 'he', 'boy'), ('her', 'she', 'girl'), ('its', 'it', 'cat'), ('our', 'we', 'we'), ('their', 'they', 'children')]
    hh = ''.join('<button class="house" data-pos="%s" data-pron="%s"><span class="roof"></span><span class="walls">%s<b lang="en">%s</b></span><span class="door" lang="en"></span></button>'
                 % (pos, pr, img(im), pr) for pos, pr, im in houses)
    tiles = ''.join('<button class="tile" data-pron="%s" data-ua="%s">%s</button>' % (PRON[w], esc(PRON_UA[w]), w)
                    for w in ['their', 'my', 'our', 'her', 'its', 'his'])
    G.append('<h2>Завдання 1. Чий будиночок?</h2><p>Перетягни слово до будиночка, до якого воно пасує. Можна й так: натисни слово, а потім будиночок.</p>'
             '<div class="card q sample"><span class="tag">Зразок</span><div class="demo"><div class="house full demo"><span class="roof"></span><span class="walls">%s<b lang="en">you</b></span>'
             '<span class="door" lang="en">your</span></div></div><div class="result ok">✅ you → your</div></div>'
             '<div class="card hbox" data-units="6"><div class="houses">%s</div><div class="tray" lang="en">%s</div><p class="status"></p></div>' % (img('you'), hh, tiles))
    G.append(task('Завдання 2. Чия це річ?', 'Під картинкою написано, хто це. Вибери слово в пропуск.', [
        poss_item('girl:she', 'bike', 'her', ['his', 'its'], sample=True),
        poss_item('boy:he', 'doll', 'his', ['her', 'its']),
        poss_item('girl:she', 'robot', 'her', ['his', 'its']),
        poss_item('dog-c:it', 'ball', 'its', ['his', 'her']),
        poss_item('we:we', 'car', 'our', ['their', 'my']),
    ]))
    G.append(writing(
        task_no(G),
        S(["It's", 'her', 'doll', '.'], ['girl-doll'], 'its', why('its — для тварини чи речі. Дівчинка — her.'), {1: 'Тут — «чий»: my, his, her…', 2: 'Тепер — що це.'}, dslot=1, drole='це слово «чий»'),
        [S(["It's", 'his', 'robot', '.'], ['boy-robot'], 'its', why('its — для тварини чи речі. Хлопчик — his.'), {1: 'Тут — «чий»: my, his, her…', 2: 'Тепер — що це.'}, dslot=1, drole='це слово «чий»'),
         S(["It's", 'our', 'car', '.'], ['we', 'car@thing'], 'is', why('is тут зайве: It\'s — це вже It is.'), {1: 'Тут — «чий»: my, his, our…', 2: 'Тепер — що це.'}, dslot=1, drole='це слово «чий»'),
         S(["It's", 'their', 'kite', '.'], ['children', 'kite@thing'], 'its', why('its — для тварини чи речі. Діти — their.'), {1: 'Тут — «чий»: my, his, their…', 2: 'Тепер — що це.'}, dslot=1, drole='це слово «чий»')],
        dict(instr='Напиши три речення: чия це іграшка — твоя (my), хлопчика (his) чи дівчинки (her).',
             lines=["It's my kite.", "It's his car.", "It's her doll."],
             note='his — хлопчик чи чоловік. her — дівчинка чи жінка.',
             bank=['ball', 'doll', 'car', 'kite', 'bike', 'train', 'robot', 'radio'])))
    return dict(n=4, emoji='🏠', title='my · your · his · her · its · our · their', short='my · his · her', item='kite', words=words,
                wtasks=wtasks, game=game_balloons(words), gtasks=G)


def p_ua(p):
    return {'I': 'я', 'you': 'ти', 'he': 'він', 'she': 'вона', 'it': 'воно', 'we': 'ми', 'they': 'вони'}[p]


def hh_why(p, right):
    if right == 'has':
        return why('%s — %s → has got.' % (p, 'одна людина' if p in ('he', 'she') else 'одна тварина чи річ'))
    return why('%s — %s → have got.' % (p, {'I': '«я»', 'you': '«ти»', 'we': '«ми»', 'they': '«вони», їх багато'}[p]))


def hh_item(text, p, right, pic_name, sample=False):
    wrong = 'have' if right == 'has' else 'has'
    return gap_item(text, right, [(wrong, hh_why(p, right))], pics(pic_name), sample=sample)


def build_block5():
    words = ['head', 'body', 'arm', 'hand', 'leg', 'feet', 'wing', 'ear', 'eye', 'nose', 'mouth', 'hair', 'trunk']
    wtasks = [
        task('Завдання 1. Слово — картинка', 'Прочитай слово і натисни потрібну картинку.',
             [t_w2p('ear', ['body', 'arm'], True), t_w2p('nose', ['mouth', 'ear']),
              t_w2p('hand', ['leg', 'wing']), t_w2p('wing', ['hair', 'trunk'])]),
        task('Завдання 2. Картинка — слово', 'Подивись на картинку і вибери слово.',
             [t_p2w('head', ['leg', 'wing'], True), t_p2w('eye', ['nose', 'hair']),
              t_p2w('trunk', ['wing', 'hand']), t_p2w('mouth', ['arm', 'ear'])]),
        task('Завдання 3. Переклад', 'Прочитай українське слово і вибери англійське.',
             [t_u2e('body', ['head', 'leg'], True), t_u2e('head', ['hand', 'body']),
              t_u2e('hair', ['head', 'ear']), t_u2e('trunk', ['nose', 'arm'])]),
        task('Завдання 4. Збери слово', 'Натискай літери по порядку, щоб скласти слово.',
             [t_unscramble('nose', True), t_unscramble('head'), t_unscramble('hand'), t_unscramble('mouth')]),
    ]
    cards = [
        rule_card([P('me'), P('you'), P('we'), P('children')], form('I · you · we · they', 'have got', '(у мене, у тебе, у нас, у них) є'), "I've got = I have got",
                  [("I've got a bag.", 'У мене є сумка.'), ("They've got bikes.", 'У них є велосипеди.')]),
        rule_card([P('boy'), P('girl'), P('cat')], form('he · she · it', 'has got', '(у нього, у неї) є'), "She's got = She has got",
                  [("She's got a cat.", 'У неї є кіт.'), ("The elephant has got a long trunk.", 'У слона є довгий хобот.')]),
        rule_card([P('boy-empty')], form('haven\'t got · hasn\'t', 'got', 'не маю · не має'), "haven't = have not · hasn't = has not",
                  [("He hasn't got a ball.", 'У нього немає м\'яча.')]),
        rule_card([P('bike')], form('Have you got…?', '', 'Чи є в тебе…?'), 'Відповідь: Yes, I have. / No, I haven\'t.',
                  [('Have you got a bike?', 'У тебе є велосипед?'), ('Yes, I have.', 'Так, є.'), ("No, I haven't.", 'Ні, немає.')]),
        rule_card([P('butterfly')], form('Has it got…?', '', 'Чи є в нього…?'), 'Відповідь: Yes, it has. / No, it hasn\'t.',
                  [('Has it got wings? Yes, it has.', 'У нього є крила? Так.'), ("Has it got a trunk? No, it hasn't.", 'У нього є хобот? Ні.')]),
    ]
    G = ['<h2>have got чи has got?</h2><p>Англійське «у мене є» теж змінюється.</p><div class="fcards">%s</div>' % ''.join(cards)]
    G.append(task('Завдання 1. have чи has?', 'Подивись на картинку і вибери слово в пропуск.', [
        hh_item('He ___ got big feet.', 'he', 'has', 'big-feet', True),
        hh_item('I ___ got two hands.', 'I', 'have', 'hands'),
        hh_item('She ___ got long hair.', 'she', 'has', 'long-hair-c'),
        hh_item('It ___ got a trunk.', 'it', 'has', 'elephant'),
        hh_item('It ___ got wings.', 'it', 'has', 'duck-wings'),
    ]))
    G.append(task('Завдання 2. Є чи немає?', 'Прочитай питання, подивись на картинку і вибери відповідь.', [
        sent_item('Has it got a trunk?', 'Yes, it has.', [("No, it hasn't.", why('Подивись: у слона є хобот → Yes.')),
                                                          ('Yes, it have.', why('it — одна тварина → Yes, it has.'))], pics('elephant'), sample=True),
        sent_item('Has it got wings?', 'Yes, it has.', [("No, it hasn't.", why('Подивись: у метелика є крила → Yes.')),
                                                        ('Yes, it have.', why('it — одна тварина → Yes, it has.'))], pics('butterfly')),
        sent_item('Has it got a trunk?', "No, it hasn't.", [('Yes, it has.', why('Подивись: у тигра немає хобота → No.')),
                                                             ("No, he hasn't.", why('Тигр — це it («воно»), а не he.'))], pics('tiger')),
        sent_item('Хто це?', 'She has got long hair.', [('She have got long hair.', why('she — одна людина → has got.')),
                                                        ('He has got long hair.', why('Це дівчинка — she («вона»), а не he.'))], pics('long-hair-c')),
        sent_item('Has he got big feet?', 'Yes, he has.', [("No, he hasn't.", why('Подивись: у хлопчика величезні ступні → Yes.')),
                                                           ('Yes, he have.', why('he — одна людина → Yes, he has.'))], pics('big-feet-2')),
    ]))
    G.append(writing(
        task_no(G),
        S(['I', 'have', 'got', 'a', 'bike', '.'], ['me', 'bike@thing'], 'has', why(hh_why('I', 'have')), {1: 'Тут — have чи has.', 2: 'Далі завжди got.', 3: 'Спершу a, потім слово.', 4: 'Тепер — слово з картинки.'}, dslot=1, drole='це have чи has'),
        [S(['She', 'has', 'got', 'a', 'doll', '.'], ['girl-doll'], 'have', why(hh_why('she', 'has')), {1: 'Тут — have чи has.', 2: 'Далі завжди got.', 3: 'Спершу a, потім слово.', 4: 'Тепер — слово з картинки.'}, dslot=1, drole='це have чи has'),
         S(['They', 'have', 'got', 'bikes', '.'], ['children', 'blue-bikes@thing'], 'has', why(hh_why('they', 'have')), {1: 'Тут — have чи has.', 2: 'Далі завжди got.', 3: 'Тепер — що в них.'}, dslot=1, drole='це have чи has'),
         S(['He', 'has', 'got', 'big', 'ears', '.'], ['big-ears'], 'have', why(hh_why('he', 'has')), {1: 'Тут — have чи has.', 2: 'Далі завжди got.', 3: 'Спершу — який розмір.', 4: 'Тепер — слово з картинки.'}, dslot=1, drole='це have чи has')],
        dict(instr='Напиши три речення про себе і про рідних.',
             lines=['I am happy.', 'I have got a bike.', 'My dad has got a car.'],
             bank=[['happy', 'strong', 'funny'], ['bike', 'ball', 'robot', 'car', 'bag'], ['mum', 'dad', 'sister']],
             note='have — I, you, we, they. has — he, she, it.')))
    return dict(n=5, emoji='🦋', title='have got · has got', short='have got', item='butterfly', words=words, wtasks=wtasks,
                game=game_memory(['eye', 'ear', 'nose', 'mouth', 'leg', 'wing']), gtasks=G)


# ───────────────────────── сторінка ─────────────────────────
def half_html(b, h):
    n = b['n']
    d = 2 * n - 1 if h == 'w' else 2 * n
    if h == 'w':
        title, content = 'Слова', ('<h2>Словничок</h2><p>Натискай 🔊, слухай і повторюй вголос.</p>' + dictionary(b['words'])
                                   + ''.join(b['wtasks']) + b['game'])
        scarf = '#1f5c45'
        sub = '<p class="bwords" lang="en">%s</p>' % esc(', '.join(b['words']))
    else:
        title, content = 'Граматика', ''.join(b['gtasks'])
        scarf = '#a8324a'
        sub = ''
    if d < 10:
        nxt = '<div class="nextrow"><button class="nextbtn" type="button" data-goto="%d">Наступний день ▶</button></div>' % (d + 1)
    else:
        nxt = '<div class="nextrow"><button class="nextbtn" type="button" data-goto="1">До першого дня ▶</button></div>'
    head = ('<div class="hhead"><div><p class="dayno">День %d · <span class="de">%s</span> <span lang="en">%s</span></p>'
            '<h3 class="hh">%s</h3>%s<p class="hlabel" aria-live="polite"></p></div>'
            '<div class="snowman" data-item="%s" data-scarf="%s"></div></div>' % (d, b['emoji'], esc(b['short']), title, sub, b['item'], scarf))
    return '<div class="half" id="b%d%s" data-half="b%d%s" data-h="%s" data-day="%d">%s%s%s</div>' % (n, h, n, h, h, d, head, content, nxt)


def block_html(b):
    n = b['n']
    return '<section class="block" id="b%d" data-b="%d" hidden>%s%s</section>' % (n, n, half_html(b, 'w'), half_html(b, 'g'))


PARENTS = '''<div class="card key parents">
  <b>Для батьків — що повторюємо (2 дні на тему):</b>
  <ol>
    <li><b>Дні 1–2.</b> <i lang="en">a / an</i> (перед приголосним і голосним звуком), <i lang="en">It's… / They're…</i>, питання <i lang="en">What's this? / What are they?</i>. Слова: тварини, шкільні речі.</li>
    <li><b>Дні 3–4.</b> <i lang="en">am / is / are</i> з усіма сімома займенниками, короткі форми й заперечення. Слова: родина, професії та казкові герої.</li>
    <li><b>Дні 5–6.</b> Питання <i lang="en">Is he…? Are they…?</i> і короткі відповіді <i lang="en">Yes, he is. / No, he isn't.</i> Слова: прикметники (великий, сумний, швидкий…).</li>
    <li><b>Дні 7–8.</b> <i lang="en">my, your, his, her, its, our, their</i>: his / her залежить від власника, а не від речі. Слова: іграшки.</li>
    <li><b>Дні 9–10.</b> <i lang="en">have got / has got</i>, питання <i lang="en">Have you got…? Has it got…?</i> і відповіді. Слова: частини тіла.</li>
  </ol>
  <b>Типові помилки:</b>
  <ol>
    <li><span class="bad-good" lang="en"><s>It's a apple</s> → It's an apple</span>, <span class="bad-good" lang="en"><s>They're a pen</s> → They're pens</span></li>
    <li><span class="bad-good" lang="en"><s>He are a king</s> → He is a king</span>, <span class="bad-good" lang="en"><s>I are happy</s> → I am happy</span></li>
    <li><span class="bad-good" lang="en"><s>Yes, he does</s> → Yes, he is</span></li>
    <li><span class="bad-good" lang="en"><s>It's he kite</s> → It's his kite</span>, <span class="bad-good" lang="en"><s>her doll</s> (про хлопчика) → his doll</span></li>
    <li><span class="bad-good" lang="en"><s>He have got</s> → He has got</span>, <span class="bad-good" lang="en"><s>She've got</s> → She's got</span></li>
  </ol>
  <p>Сторінку можна проходити самостійно: 10 днів, по ~15 хвилин на день, у будь-якому порядку, але краще по черзі. У кожної теми два дні: «Слова» і «Граматика». Неправильна відповідь не штрафується: під нею з'являється пояснення. Разом на всі канікули — приблизно 2,5 години. Письмо — наприкінці кожного дня «Граматика»: дитина складає на екрані три речення, переписує їх у зошит і пише свої (в останній день — три свої). Помилку в зошиті не закреслюйте жирно — виправте поруч і запишіть речення ще раз.</p>
  <p>Прогрес зберігається в цьому браузері на цьому пристрої: біля дня з'являється ✓, коли зліплено його сніговика. Якщо відкрити сторінку на іншому пристрої або очистити дані браузера, відмітки почнуться з початку.</p>
</div>'''


def build():
    blocks = [build_block1(), build_block2(), build_block3(), build_block4(), build_block5()]
    css = open(os.path.join(HERE, 'winter_revision', 'winter.css'), encoding='utf-8').read()
    js = open(os.path.join(HERE, 'winter_revision', 'winter.js'), encoding='utf-8').read()
    js = js.replace('/*FH*/[]', json.dumps(sorted({slug(w) for b in blocks for w in b['words']})))
    tabs = ''.join(
        '<button class="tab" data-d="%d" type="button" role="tab" aria-selected="false" aria-label="День %d: %s — %s"><span class="fl">✓</span>'
        '<span class="tn">День %d</span><span class="te">%s</span><small><span class="tl" lang="en">%s</span> <span class="tk">%s</span><span class="tks">%s</span></small></button>'
        % (d, d, esc(b['short']), 'слова' if d % 2 else 'граматика', d, b['emoji'], esc(b['short']), 'Слова' if d % 2 else 'Граматика', 'Слова' if d % 2 else 'Грам.')
        for d, b in [(2 * b['n'] - 1 + k, b) for b in blocks for k in (0, 1)])
    snow = '<i></i>' * 14
    page = '''<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Повторюємо на зимових канікулах · English with Oleksandr</title>
<meta name="description" content="2 клас, зимові канікули: 10 днів повторення першого семестру — слова й граматика, ігри та сніговики.">
<link rel="stylesheet" href="../style.css?v=2">
<style>
%(css)s
</style>
</head>
<body data-quiet>
<main>
<header class="hero">
  <div class="snow" aria-hidden="true">%(snow)s</div>
  <div class="herotext">
    <p class="site"><b>English with Oleksandr</b> · 2 клас</p>
    <h1>Повторюємо на зимових канікулах</h1>
    <p class="lead">10 днів, по ~15 хв на день, у будь-якому порядку, але краще по черзі. Кожна тема має день «Слова» і день «Граматика» (разом ~2,5 години). Увімкни звук <span class="spk">🔊</span>.</p>
  </div>
  <div class="heroimg" role="img" aria-label="Сніговик і дівчинка в шапці"></div>
</header>

<div class="card notebook">
  <p><b>Потрібен звичайний зошит у лінію</b> (не робочий зошит Fly High). Перша картка в кожному завданні — <b>зразок</b>. Кожна правильна відповідь додає частинку сніговикові ⛄</p>
</div>

<nav class="tabs" role="tablist" aria-label="Дні повторення">%(tabs)s</nav>
<p class="trophy" aria-live="polite">🏆 Усі 10 днів пройдено!</p>

%(blocks)s

%(parents)s

<footer>Для батьків: сторінку дитина може пройти сама. Без звуку відповіді не озвучуються; 🔊 — запис британської вимови.</footer>
</main>
<script>
%(js)s
</script>
</body>
</html>
''' % dict(css=css, snow=snow, tabs=tabs, blocks='\n\n'.join(block_html(b) for b in blocks), parents=PARENTS, js=js)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    return blocks


def main():
    blocks = build()
    phrases = sorted(set(SAID))
    fh = {slug(w) for b in blocks for w in b['words']}
    nofh = [w for w in fh if not os.path.exists(os.path.join(AUDIO, 'fh', w + '.mp3'))]
    single = sorted({slug(t) for t in phrases if ' ' not in t.strip()} - fh)
    print('слів диктора (audio/fh): %d, без файлу: %s; одиночні 🔊 поза списком: %s' % (len(fh), nofh, single))
    missing = [t for t in phrases if not os.path.exists(os.path.join(AUDIO, slug(t) + '.mp3'))]
    print('сторінка:', OUT, '(%d KB)' % (os.path.getsize(OUT) // 1024))
    for b in blocks:
        print('день %d–%d: %d слів: %s' % (2*b['n']-1, 2*b['n'], len(b['words']), ', '.join(b['words'])))
    print('нові обрізані картинки (%d): %s' % (len(CROPPED), ', '.join(CROPPED)))
    print('фраз для озвучення: %d, без mp3: %d' % (len(phrases), len(missing)))
    for t in missing:
        print('   нема mp3:', t)
    for w in WARN:
        print('УВАГА', w)
    return 0


if __name__ == '__main__':
    sys.exit(main())
