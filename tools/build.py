#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""從投影片 pptx 產生 index.html（文字、備忘稿、提示詞全部直接抽自 pptx）。
用法：python3 tools/build.py /path/to/Meta-Muse-v4.pptx"""
import sys, re, html, os
from pptx import Presentation

DECK = sys.argv[1] if len(sys.argv) > 1 else '/workspace/slides/muse-mobile-v2-67UZWS/Meta-Muse-v4.pptx'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')
prs = Presentation(DECK)
slides = list(prs.slides)
e = html.escape

def walk(shapes):
    for sh in shapes:
        if sh.shape_type == 6: yield from walk(sh.shapes)
        else: yield sh

def slide_paras(n):
    out = []
    for sh in walk(slides[n-1].shapes):
        if sh.has_text_frame:
            out += [p.text for p in sh.text_frame.paragraphs]
        elif getattr(sh, 'has_table', False) and sh.has_table:
            for r in sh.table.rows:
                out += [c.text for c in r.cells]
    return out

def notes(n):
    s = slides[n-1]
    return s.notes_slide.notes_text_frame.text.split('\n') if s.has_notes_slide else []

def box(n, prefix):
    for sh in walk(slides[n-1].shapes):
        if sh.has_text_frame and sh.text_frame.text.startswith(prefix):
            return [p.text for p in sh.text_frame.paragraphs]
    raise KeyError((n, prefix))

norm = lambda s: re.sub(r'\s+', '', s)
PROMPT_IDS = []; PROMPT_TEXT = {}
def P(pid, label, text):
    PROMPT_IDS.append(pid); PROMPT_TEXT[pid] = text
    return (f'<div class="pblock" data-prompt="{pid}"><div class="phead"><span class="plabel">{e(label)}</span>'
            f'<button type="button" class="copy-btn" data-label="一鍵複製" aria-label="一鍵複製：{e(label)}"><span class="copy-txt">一鍵複製</span></button></div>'
            f'<pre class="ptext" id="{pid}" tabindex="0">{e(text)}</pre></div>')

def prompt_from_slide(n, pid, label):
    """投影片上「提示詞（請複製貼上）」文字框：第一段是標題，其餘為提示詞，去掉最外層「」；並和備忘稿逐字比對。"""
    ps = box(n, '提示詞（請複製貼上）')
    assert ps[0].startswith('提示詞（請複製貼上）')
    if len(ps) > 1:
        body = ps[1:]
    else:   # 標題與提示詞是兩個文字框：取該頁以「開頭、」結尾的最長文字框
        cands = [[p.text for p in sh.text_frame.paragraphs] for sh in walk(slides[n-1].shapes)
                 if sh.has_text_frame and sh.text_frame.text.startswith('「') and sh.text_frame.text.endswith('」')]
        body = max(cands, key=lambda c: len(''.join(c)))
    text = '\n'.join(body)
    assert text.startswith('「') and text.endswith('」'), (n, text[:5], text[-5:])
    text = text[1:-1]
    nl = notes(n); k = next(i for i, l in enumerate(nl) if l.startswith('提示詞（請複製貼上）'))
    src = [l for l in nl[k+1:] if not l.startswith('來源')]
    ntext = '\n'.join(src); assert ntext.startswith('「') and ntext.endswith('」')
    assert norm(ntext[1:-1]) == norm(text), f'第 {n} 頁投影片與備忘稿提示詞不一致'
    return P(pid, label, text)

def IMG(name, alt, ar=None, cap=None, cls='', eager=False, pos=None):
    st = ''
    if ar: st += f'aspect-ratio:{ar};'
    if pos: st += f'object-position:{pos};'
    lz = '' if eager else ' loading="lazy"'
    c = f'<figcaption class="ui">{e(cap)}</figcaption>' if cap else ''
    return (f'<figure class="photo {cls}"><img src="assets/img/{name}" alt="{e(alt)}"{lz} decoding="async"'
            + (f' style="{st}"' if st else '') + f'>{c}</figure>')

def CARD(head, body, color='o', cls=''):
    return f'<div class="card c-{color} {cls}"><h3>{head}</h3><div class="cb">{body}</div></div>'
def UL(items): return '<ul class="dots">' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'
def BR(*lines): return '<br>'.join(lines)
def KEY(label, body): return f'<p class="key"><b>{label}</b>{body}</p>'
def WARN(body): return f'<p class="caveat">{body}</p>'

URL = re.compile(r'^來源：(https?://\S+)$')
def NOTE(n):
    ls = notes(n); body = []; srcs = []
    for l in ls:
        if not l.strip(): continue
        m = URL.match(l.strip())
        if m: srcs.append(m.group(1)); continue
        if l.startswith('提示詞（請複製貼上）'): break   # 提示詞已放在上方複製區塊
        body.append(l)
    # 備忘稿有些頁在提示詞後才列來源
    if not srcs:
        pass
    for l in ls:
        m = URL.match(l.strip())
        if m and m.group(1) not in srcs: srcs.append(m.group(1))
    h = '<details class="more"><summary>老師口述重點與資料來源（點開看）</summary>' + ''.join(f'<p>{e(l)}</p>' for l in body)
    if srcs:
        h += '<p class="srcs"><b>資料來源</b></p><ul class="src">' + ''.join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(u)}</a></li>' for u in srcs) + '</ul>'
    return h + '</details>'

S = []
def slide(title, inner, cls='', hero=False):
    n = len(S) + 1
    head = '' if hero else f'<header class="sh"><span class="num" aria-hidden="true">{n}</span><h2>{e(title)}</h2></header>'
    S.append((title, f'<section class="slide {cls}" id="s{n}" data-title="{e(title)}" aria-label="第 {n} 頁：{e(title)}"><div class="wrap">{head}{inner}</div></section>'))

AI = 'AI 生成示意照片'
# 1 封面
slide('封面', f'''
<div class="hero-grid">
  <div class="hero-text">
    <h1>Meta Muse<br>手機實作</h1>
    <p class="hero-sub">認識你的第一個 AI 代理</p>
    <p class="lecturer">社區大學 AI 應用課・林文彬老師</p>
    <p><a class="go" href="#2">開始上課 ›</a></p>
    <p class="hint ui">用下方「上一頁／下一頁」、手機左右滑動，或電腦鍵盤 ← → 翻頁。</p>
  </div>
  {IMG('s01-cover.jpg','社區教室裡長輩們拿著手機互相討論（AI 生成真人寫實照片）','3/4',cap=AI+'，不是 Muse 的實際畫面',eager=True,pos='50% 30%',cls='hp-single')}
</div>{NOTE(1)}''', cls='hero', hero=True)

# 2 課程流程
slide('課程流程', f'''
<p class="lede">全程約 90 分鐘。請拿出自己的手機，跟著老師一步一步做。</p>
<div class="bands">
  <div class="band b-o"><div class="bh"><b>第一段</b><span>25 分</span></div><ul class="chk"><li>認識 AI 代理</li><li>Muse 下載登入</li></ul></div>
  <div class="band b-y"><div class="bh"><b>第二段</b><span>50 分</span></div><ul class="chk"><li>外送訂餐 15 分</li><li>美股盤前 15 分</li><li>Gmail 20 分</li></ul></div>
  <div class="band b-b"><div class="bh"><b>第三段</b><span>15 分</span></div><ul class="chk"><li>安全回顧</li><li>問答</li></ul></div>
</div>
<h3 class="h3">上課前準備</h3>
<ol class="order"><li>手機充飽電、連上網路</li><li>準備好 Meta 帳號與密碼</li><li>有問題隨時舉手發問</li></ol>
{NOTE(2)}''')

# 3 什麼是 AI 代理
slide('什麼是 AI 代理？', f'''
<div class="rows3">
  <div class="r3"><span class="rn">01</span><b class="pill p-o">聊天 AI</b><span class="rt">你問一句，它答一句</span></div>
  <div class="r3"><span class="rn">02</span><b class="pill p-y">AI 代理</b><span class="rt">你給目標，它自己拆步驟動手做</span></div>
  <div class="r3"><span class="rn">03</span><b class="pill p-b">停下來</b><span class="rt">需要你決定時，它才停下來問你</span></div>
</div>{NOTE(3)}''')

# 4 比較表
tbl = None
for sh in walk(slides[3].shapes):
    if getattr(sh, 'has_table', False) and sh.has_table: tbl = sh.table
rows = [[c.text for c in r.cells] for r in tbl.rows]
head, body = rows[0], rows[1:]
trs = ''.join(f'<tr><th scope="row">{e(r[0])}</th><td data-label="{e(head[1])}">{e(r[1])}</td><td data-label="{e(head[2])}" class="hl">{e(r[2])}</td></tr>' for r in body)
slide('聊天 AI 和代理 Muse 差在哪？', f'''
<table class="cmp"><thead><tr><th>{e(head[0])}</th><th>{e(head[1])}</th><th class="hl">{e(head[2])}</th></tr></thead><tbody>{trs}</tbody></table>
{NOTE(4)}''')

# 5 五步驟
slide('Muse 做事的五個步驟', f'''
<div class="five5">
  {CARD('① 接到目標','<p class="sub">你用一句話說目標</p>'+UL(['例：「週末台南一日遊」']),'o')}
  {CARD('② 自己規劃','<p class="sub">拆成一個個步驟</p>'+UL(['資訊不夠時，先問你人數、預算、日期']),'y')}
  {CARD('③ 用工具做事','<p class="sub">瀏覽器＋連接器</p>'+UL(['雲端瀏覽器開網頁、比價、填表','連接器讀取 Gmail、日曆、IG']),'b')}
  {CARD('④ 行動前先問你','<p class="sub">跳出核准卡</p>'+UL(['寄信、下單、付款前先問你','按「允許」才繼續']),'g')}
  {CARD('⑤ 回報結果','<p class="sub">整理好給你看</p>'+UL(['用表格、清單或檔案回報']),'o')}
</div>{NOTE(5)}''')

# 6 七個特色
feat = [('關掉 App 繼續做','在背景做事，有進度再通知你'),('排程與重複任務','可設每天、每週自動執行'),('記憶','可查看、修改，也能叫它忘記'),
        ('可觀看、可接手','「開啟瀏覽器」看它做，也能「取得瀏覽器控制權」'),('安全把關','獨立安全代理 Sentinel 把關對外動作'),
        ('專屬「空間」','行程表、記帳表，會自己更新'),('產出檔案','PDF、試算表、文件，存在「資料庫」')]
fh = ''.join(f'<li class="ft"><span class="fn">{i+1}</span><div><b>{e(a)}</b><span>{e(b)}</span></div></li>' for i, (a, b) in enumerate(feat))
slide('代理的七個特色', f'''
<p class="lede">除了聊天，Muse 還有這些「代理」才有的能力</p>
<div class="cols c2 top">
  <div><ol class="feats">{fh}</ol><p class="mark">※ 台灣版可產出的檔案類型尚未確認</p></div>
  {IMG('s06-notify.jpg','在家餐桌前看手機通知的女士（AI 生成真人寫實照片）','1/1',cap=AI,pos='50% 30%')}
</div>{NOTE(6)}''')

# 7 雲端瀏覽器
slide('雲端瀏覽器：看它做，也能接手', f'''
<div class="cols c2 top">
  <div>
    {UL(['Muse 在 Meta 的雲端電腦（Muse Secure VM）開網頁，不是用你手機的瀏覽器','關掉 App，它也會繼續做','點「開啟瀏覽器」看它即時操作（網頁版叫「開啟預覽」）','要登入或輸入驗證碼時，點「取得瀏覽器控制權」自己接手'])}
    {KEY('注意','在雲端瀏覽器登入，跟你手機上的外送 App 登入是兩回事')}
  </div>
  {IMG('s07-sofa.jpg','坐在沙發上專心看手機的男士（AI 生成真人寫實照片）','4/3',cap=AI+'，不是 Muse 實際畫面',pos='50% 30%')}
</div>{NOTE(7)}''')

# 8 九大類
slide('Muse 能做的九大類', f'''
<p class="lede">九大類用途，歸納成四組來看</p>
<div class="cols c4">
  {CARD('購物・旅遊','<p class="sub">比價、訂位都能代勞</p>'+UL(['比價','降價追蹤','訂位訂票']),'o')}
  {CARD('信件・研究','<p class="sub">幫你讀、幫你整理</p>'+UL(['整理信件、行事曆','定時新聞、股市摘要']),'y')}
  {CARD('提醒・IG 收藏','<p class="sub">記得你記不住的事</p>'+UL(['繳費提醒','整理收藏的食譜、餐廳']),'b')}
  {CARD('空間・檔案・學習','<p class="sub">做出看得見的成果</p>'+UL(['行程頁、記帳表','PDF 檔案','學習計畫']),'g')}
</div>{NOTE(8)}''')

# 9 生活例子（上）
slide('生活例子（上）', f'''
<p class="lede">從生活小事開始，交給 Muse 去跑腿</p>
<div class="cols c2">
  {CARD('比價','<p>問它 AirPods 在 momo、PChome、蝦皮哪家便宜</p>','o')}
  {CARD('訂位訂票','<p>用 inline 查餐廳空位；台鐵查班次，停在付款前；每小時幫你看高鐵空位</p>','y')}
  {CARD('信件行事曆','<p>未讀信分成「今天要回」「有空再看」「廣告」；找出撞期的行程</p>','b')}
  {CARD('定時摘要','<p>每天整理 5 則重要新聞，附上來源</p>','g')}
</div>
<p class="mark">※ 合作夥伴陸續上線，實際可用服務以 App 內顯示為準</p>{NOTE(9)}''')

# 10 生活例子（下）
slide('生活例子（下）', f'''
<div class="cols c2 top">
  <div class="stack">
    <div class="hero-card"><b class="hk">繳卡費提醒</b><span class="hbig">每月 5 號</span><p>每個月 5 號提醒你繳信用卡費</p><p class="sub2">設定一次，之後每個月自動提醒</p></div>
    {CARD('IG 收藏','<p>把收藏的食譜 Reels 整理成食材採買清單</p>','y')}
    {CARD('專屬空間','<p>關西 5 天 4 夜旅遊頁、家庭記帳表</p>','b')}
    {CARD('產出檔案','<p>把社區活動公告整理成一頁 A4 PDF</p>','g')}
    {CARD('學習計畫','<p>三個月學基礎日文，每週日晚上 8 點問你進度</p>','o')}
  </div>
  {IMG('s10-kitchen.jpg','廚房裡一起看手機規劃採買的夫妻（AI 生成真人寫實照片）','1/1',cap=AI,pos='50% 40%')}
</div>{NOTE(10)}''')

# 11 下載與登入
slide('手機下載與登入', f'''
<ol class="steps4">
  <li class="st"><span class="sn">①</span><div><b>下載 App</b><p>下載「Muse from Meta」（iOS 18 以上或 Android）</p><p>認明開發者 Meta Platforms, Inc.，商店有名字很像的 App</p></div></li>
  <li class="st"><span class="sn">②</span><div><b>登入</b><p>滿 18 歲，用 Meta 帳號登入</p></div></li>
  <li class="st"><span class="sn">③</span><div><b>打開通知</b><p>打開通知，才收得到進度和核准</p></div></li>
  <li class="st"><span class="sn">④</span><div><b>設定權限</b><p>權限設成「一律詢問」，每次動作前先問你</p></div></li>
</ol>
<p class="mark">※ 免費版每週有用量上限（官方未公布數字）</p>{NOTE(11)}''')

# 12 隱私
slide('隱私先設定好', f'''
<p class="lede">開始用之前，先做好這三件事</p>
<div class="cols c2 top">
  <ol class="order big">
    <li><b>關掉 AI 訓練選項</b>先關掉「協助改善我們的 AI 模型」（預設是開的）</li>
    <li><b>敏感帳號先別連</b>公司信箱、網路銀行等敏感帳號，先不要連</li>
    <li><b>用完可以斷開</b>到設定斷開連接器，也能叫它「忘記」某件事</li>
  </ol>
  {IMG('s12-privacy.jpg','在家調整手機設定的長輩（AI 生成真人寫實照片）','3/4',cap=AI,pos='50% 30%',cls='tall')}
</div>{NOTE(12)}''')

# 13 範例一
slide('範例一：用 AI 幫我外送訂餐', f'''
<p class="lede">這個範例看什麼：Muse 自己拆步驟、在雲端瀏覽器上找餐廳比價、加入購物車，最後跳出核准卡等你決定</p>
<div class="cols c2 top">
  <div class="stack">
    <div class="alert a-r"><span class="ai">停</span><div><b>重要：做到「送出訂單前」就停</b><p>課堂上示範按「拒絕」，不真的下單、不付款</p></div></div>
    <div class="alert a-y"><span class="ai">!</span><div><b>注意：外送平台限制</b><p>台灣首波合作夥伴裡沒有 Uber Eats、foodpanda；外送網站可能要求登入或擋住自動操作 ※</p></div></div>
    <p class="key"><b>備案</b>改用 inline 查餐廳訂位（有台灣實測成功）</p>
  </div>
  {IMG('s13-bento.jpg','拿著手機、桌上放著雞腿便當的長輩（AI 生成真人寫實照片）','4/3',cap=AI,pos='50% 40%')}
</div>{NOTE(13)}''')

# 14 範例一操作 + 提示詞
steps14 = [('畫面 1','打開 Muse App，進入聊天'),('畫面 2','貼上提示詞，送出'),('畫面 3','點「開啟瀏覽器」，看它找餐廳、比價'),('畫面 4','需要登入時，點「取得瀏覽器控制權」自己輸入'),('畫面 5','核准卡出現，按「拒絕」')]
sh14 = ''.join(f'<li class="ss"><span class="sn2">{i+1}</span><div><b>{a}</b><span>{b}</span></div></li>' for i, (a, b) in enumerate(steps14))
slide('範例一：手機操作步驟', f'''
<p class="lede">跟著老師，一個畫面做一步</p>
<div class="cols c2 top">
  <div><ol class="ssl">{sh14}</ol>{KEY('送出前停！','按拒絕')}</div>
  <div><h3 class="h3 first">提示詞（請複製貼上）</h3>{prompt_from_slide(14,'p14-delivery','外送訂餐提示詞（範例一）')}</div>
</div>{NOTE(14)}''')

# 15 範例二
slide('範例二：每晚 8:00 美股盤前分析', f'''
<p class="lede">這個範例看什麼：排程——定時、重複執行，關掉 App 它也會自己做</p>
<div class="cols c2 top">
  <div class="stack">
    {CARD('怎麼設定','<p>直接在聊天裡用講的，不用找按鈕</p>','o')}
    <div class="alert a-y"><span class="ai">!</span><div><b>用量提醒</b><p>每次執行都會用到免費額度</p></div></div>
  </div>
  <div><h3 class="h3 first">提示詞（請複製貼上）</h3>{prompt_from_slide(15,'p15-us-premarket','每晚 8:00 美股盤前分析提示詞（範例二）')}</div>
</div>
<p class="disc">本範例僅為 AI 操作示範，不構成投資建議</p>{NOTE(15)}''')

# 16 時差
slide('範例二：時差與排程管理', f'''
<div class="cols c2">
  <div class="card c-b"><h3>冬令（現在）</h3><div class="cb big2"><p>台灣 20:00 = 美東 07:00</p><p>美股開盤 = 台灣 22:30</p></div></div>
  <div class="card c-y"><h3>夏令（3 月中～11 月初）</h3><div class="cb big2"><p>台灣 20:00 = 美東 08:00</p><p>美股開盤 = 台灣 21:30</p></div></div>
</div>
<dl class="kv">
  <dt>查看排程</dt><dd>點 Muse 頭像 →「排定任務」頁籤 ※ 英文版叫 Upcoming，台灣版名稱以畫面為準</dd>
  <dt>停止排程</dt><dd>直接說「停掉每天晚上 8 點的美股盤前分析」，或在排定任務頁取消</dd>
  <dt>提醒</dt><dd>重複任務會一直執行到你取消，每次都會用到免費額度</dd>
</dl>
<p class="disc">本範例僅為 AI 操作示範，不構成投資建議</p>{NOTE(16)}''')

# 17 Gmail 連結
g17 = [('畫面 1','開始連結',['在聊天裡說「連結我的 Gmail」','或到「設定」→「連接器」']),('畫面 2','找到 Gmail',['點「Connect（連結）」']),
       ('畫面 3','看說明',['閱讀說明後點「Continue（繼續）」']),('畫面 4','登入 Google',['登入你的 Google 帳號']),('畫面 5','選權限',['權限選「唯讀」，完成 ※'])]
g17h = ''.join(f'<li class="gs"><span class="gl">{a}</span><b>{b}</b>{UL(c)}</li>' for a, b, c in g17)
slide('範例三：先連結 Gmail', f'''
{KEY('建議','用個人或測試帳號，不要用公司信箱')}
<ol class="gsteps">{g17h}</ol>
<p class="mark">※ 台灣媒體實測看到可選「唯讀」或「讀取和寫入」，以實際畫面為準</p>{NOTE(17)}''')

# 18 Gmail 檢查
slide('範例三：檢查這週該注意的信', f'''
<div class="cols c2 top">
  <div><h3 class="h3 first">提示詞（請複製貼上）</h3>{prompt_from_slide(18,'p18-gmail','Gmail 本週該關注的信 提示詞（範例三）')}</div>
  {CARD('用完怎麼斷開','<ul class="dots"><li>「設定」→「連接器」→「已連結」→ 中斷連結</li><li>斷開後它記得的內容不會自動刪除，要另外說「忘記我 Gmail 的內容」</li><li>不想連自己的信箱，可以只看老師示範</li></ul>','r')}
</div>{NOTE(18)}''')

# 19 限制
slide('目前做不到、要注意的事', f'''
<div class="cols c3">
  {CARD('台灣限制','<ul class="dots"><li>還不能代為付款，最後付款要自己來</li><li>合作夥伴（momo、PChome、蝦皮、長榮、Agoda、KKday、Klook、FunNow、inline 等）陸續上線，不一定都能用</li></ul>','r')}
  {CARD('尚未確認 ※','<ul class="dots"><li>語音模式、WhatsApp 在台灣能不能用</li><li>免費額度每週上限，官方未公布數字</li></ul>','y')}
  {CARD('自己注意','<ul class="dots"><li>AI 可能出錯，價格、日期、訂位結果要回原網站核對</li><li>有些網站會擋自動操作，要自己接手</li><li>限 18 歲以上</li></ul>','b')}
</div>{NOTE(19)}''')

# 20 安全小抄
slide('安全小抄', f'''
<div class="cols c2">
  {CARD('① 看清楚核准卡再按','<p>確認內容、金額、收件人，再按「允許」</p>','o')}
  {CARD('② 少按「一律允許」','<p>保留每一次確認的機會</p>','y')}
  {CARD('③ 結果自己核對','<p>價格、日期回原網站再看一次</p>','b')}
  {CARD('④ 不連公司信箱、網銀','<p>敏感帳號先不要交給 AI 代理</p>','g')}
</div>
<p class="key"><b>用完斷開</b>用完就到設定斷開連接器</p>{NOTE(20)}''')

# 21 回顧
slide('回顧：哪一步最像一個助理？', f'''
<div class="cols c2 top">
  <div>
    <p class="big3">哪一步最像<br>一個助理？</p>
    <p class="lede">請分享：今天三個範例裡，你覺得 Muse 哪一步最讓你驚訝？</p>
  </div>
  {IMG('s21-share.jpg','社區教室裡舉手分享的學員（AI 生成真人寫實照片）','4/3',cap=AI,pos='50% 35%')}
</div>{NOTE(21)}''')

# 22 問答
slide('問答', f'''
<div class="cols c2 top">
  <div>
    <p class="big3">問答</p>
    <p class="thx">謝謝大家</p>
    <p class="lecturer">社區大學 AI 應用課・林文彬老師</p>
  </div>
  {IMG('s22-clap.jpg','課程結束時學員鼓掌、老師微笑（AI 生成真人寫實照片）','4/3',cap='示意人物（AI 生成），非講師本人',pos='50% 35%')}
</div>{NOTE(22)}''', cls='qa')

# ================= 檢查 =================
def visible_segments(h):
    h = re.sub(r'<details.*?</details>', '', h, flags=re.S)
    h = re.sub(r'<(figcaption|p|span|div|button)[^>]*class="[^"]*\bui\b[^"]*"[^>]*>.*?</\1>', '', h, flags=re.S)
    h = re.sub(r'<pre.*?</pre>', '', h, flags=re.S)
    h = re.sub(r'<button.*?</button>', '', h, flags=re.S)
    h = re.sub(r'<br\s*/?>', '\n', h)
    segs = re.split(r'<[^>]+>|\n', h)
    return [html.unescape(s).strip() for s in segs if html.unescape(s).strip()]
extras = {}   # 不是來自投影片的網頁輔助文字（在報告列出）
unmatched = []
for i, (t, h) in enumerate(S, 1):
    deck = '\n'.join(slide_paras(i))
    deckn = norm(deck)
    sec = re.sub(r'<header class="sh">.*?</header>', '', h, flags=re.S)
    for s in visible_segments(sec):
        if len(norm(s)) <= 1: continue
        if norm(s) not in deckn: unmatched.append((i, s))
print('頁數', len(S), '提示詞', PROMPT_IDS)
print('不在投影片文字中的可見文字（需人工確認）：')
for u in unmatched: print('  ', u)
# ※ 數量對照（投影片文字 vs 網頁可見，不含老師口述）
for i, (t, h) in enumerate(S, 1):
    d = sum(p.count('※') for p in slide_paras(i))
    w = sum(s.count('※') for s in visible_segments(re.sub(r'<header class="sh">.*?</header>', '', h, flags=re.S)))
    if d or w: print(f'※ 第{i}頁 投影片{d} 網頁{w}', '' if d == w else '  <<< 不一致')
    assert d == w, f'第 {i} 頁 ※ 數量不一致'

toc = ''.join(f'<li><button type="button" data-go="{i+1}"><span class="tn">{i+1}</span><span class="tt">{e(t)}</span></button></li>' for i, (t, _) in enumerate(S))
total = len(S)
page = f'''<!DOCTYPE html>
<html lang="zh-Hant-TW">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Meta Muse 手機實作｜社區大學 AI 應用課</title>
<meta name="description" content="社區大學 AI 應用課（林文彬老師）：Meta Muse 手機實作，認識你的第一個 AI 代理。提示詞可一鍵複製。">
<meta name="theme-color" content="#2b2d33">
<meta property="og:title" content="Meta Muse 手機實作">
<meta property="og:description" content="社區大學 AI 應用課・林文彬老師｜認識你的第一個 AI 代理">
<script>document.documentElement.classList.add('js')</script>
<link rel="stylesheet" href="css/style.css">
</head>
<body>
<div id="progress" aria-hidden="true"><div id="bar"></div></div>
<main id="deck" data-total="{total}">
{chr(10).join(h for _, h in S)}
</main>
<nav id="controls" aria-label="翻頁">
  <button type="button" id="prev" aria-label="上一頁"><span aria-hidden="true">‹</span> 上一頁</button>
  <button type="button" id="tocbtn" aria-haspopup="dialog" aria-label="開啟目錄"><span aria-hidden="true">☰</span> <span id="pgno" aria-live="polite">1 / {total}</span></button>
  <button type="button" id="next" aria-label="下一頁">下一頁 <span aria-hidden="true">›</span></button>
</nav>
<div id="toc" class="toc" role="dialog" aria-modal="true" aria-label="目錄・跳頁" hidden>
  <div class="toc-panel">
    <div class="toc-head"><h2>目錄・跳頁</h2><button type="button" id="tocclose" aria-label="關閉目錄">✕</button></div>
    <ol>{toc}</ol>
  </div>
</div>
<div id="toast" role="status" aria-live="polite"></div>
<noscript><p class="nojs">此教學頁需要開啟 JavaScript 才能翻頁與一鍵複製。</p></noscript>
<script src="js/main.js"></script>
</body>
</html>
'''
open(OUT, 'w', encoding='utf-8').write(page)
