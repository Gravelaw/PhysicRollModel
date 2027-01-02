"""Page assets of the band app (HTML, CSS and JavaScript as string constants).

Kept as Python strings so that they ship in a wheel without changing ``pyproject.toml``'s
package data (which lists JSON and CSV resources only). Nothing is loaded from outside, no web
font, no inline script: the page loads ``/app.js`` and ``/app.css`` from the app itself. The one
address in the page is the text of its ``generator`` line (where the software comes from).
"""
from html import escape

from .app_name import APP_NAME, AUTHOR, ORIGIN, ORIGIN_MARK

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="band-app-token" content="{token}">
<meta name="author" content="{author}">
<meta name="generator" content="{generator}">
<title>PhysicRoll</title>
<link rel="stylesheet" href="/app.css">
<script src="/vendor/echarts.min.js" defer></script>
<script src="/app.js" defer></script>
</head>
<body>
<a class="skip" href="#app">Skip to the content</a>
<main id="app" tabindex="-1"><p>Loading PhysicRoll.</p></main>
<noscript><p>This page needs JavaScript (it runs only on this computer).</p></noscript>
</body>
</html>
"""


def page_html(token):
    return PAGE_TEMPLATE.format(
        token=escape(token, quote=True), author=escape(AUTHOR, quote=True),
        generator=escape(f'{APP_NAME} {ORIGIN} {ORIGIN_MARK}', quote=True))


APP_CSS = r''':root{--ink:#14202B;--paper:#F3F4F1;--panel:#E4E8E3;--line:#C9D0CA;--soft:#47545F;
--orange-text:#B5521A;--orange:#E0702A;--blue:#2F6FA3;--green:#2E6B4F;--amber:#8A5A00;
--red:#9B2C2C;--purple:#8E4A86;--card:#FFFFFF;--focus:#2F6FA3;--bar-old:#9AA6AE;--strip:#D5DBD6;
--strip-edge:#6B7780;color-scheme:light}
@media (prefers-color-scheme:dark){:root{--ink:#E6EBE8;--paper:#11181F;--panel:#1B252E;
--line:#33414C;--soft:#AEB9C1;--orange-text:#F0A06A;--orange:#E0702A;--blue:#7DB3E0;
--green:#7CC4A0;--amber:#E2B85C;--red:#F09A9A;--purple:#D49ACB;--card:#16202A;--focus:#7DB3E0;
--bar-old:#5C6A74;--strip:#2A3640;--strip-edge:#8C99A2;color-scheme:dark}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
h1,h2,h3,h4{font-weight:700;line-height:1.25;margin:0 0 .5rem}
h1{font-size:1.35rem}h2{font-size:1.2rem}h3{font-size:1.05rem}h4{font-size:1rem}
p{margin:.4rem 0 .7rem}
a{color:var(--blue)}
.num,.tab{font-variant-numeric:tabular-nums}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.sr{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);
white-space:nowrap}
.soft{color:var(--soft)}
.small{font-size:.875rem}
.hidden{display:none!important}
/* layout */
.topbar{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;padding:12px 16px;
border-bottom:1px solid var(--line);background:var(--card)}
.topbar .brand{display:flex;flex-direction:column;min-width:0}
.topbar .brand small{color:var(--soft)}
.topbar h1{margin:0}
.topbar .appline{flex:1 1 17rem;max-width:25rem;margin:0 auto 0 0;font-size:.82rem;line-height:1.35;color:var(--soft);
border-left:3px solid var(--orange);padding:.05rem .6rem}
.wrap{max-width:1180px;margin:0 auto;padding:16px}
.btn{display:inline-flex;align-items:center;gap:.4rem;border:1px solid var(--line);
background:var(--card);border-radius:6px;padding:.45rem .8rem;min-height:40px}
.btn:hover{border-color:var(--soft)}
.btn.primary{background:var(--ink);color:var(--paper);border-color:var(--ink);font-weight:700}
.btn.link{border:0;background:none;color:var(--blue);padding:.2rem .1rem;min-height:0;
text-decoration:underline}
.btn[disabled]{opacity:.55;cursor:not-allowed}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;
margin:0 0 16px}
.card>h2{display:flex;align-items:baseline;gap:.6rem;flex-wrap:wrap}
.howto{color:var(--soft);font-size:.92rem;margin:-.2rem 0 .8rem}
/* its fold opens from the end of the line, the list below it */
.howbox{margin:-.2rem 0 .8rem;font-size:.92rem}
.howbox>.howto,.howmore,.howmore>summary{display:inline}
.howbox>.howto~.howmore>summary{font-weight:400}.howmore>summary{color:var(--blue-text);cursor:pointer;white-space:nowrap}
.howmore>summary::before{content:"\25B8\00A0"}.howmore[open]>summary::before{content:"\25BE\00A0"}
.howmore>ul{margin:.3rem 0 0}
@media (max-width:860px){.howmore>summary{display:inline-block;min-height:40px;padding:.55rem 0}}
.screening-note{font-size:.88rem;color:var(--soft);border-left:3px solid var(--orange);
padding:.1rem .6rem;margin:.4rem 0 .8rem}
/* progress */
.progress{display:flex;gap:4px;margin:0 0 16px;padding:0;list-style:none;counter-reset:s}
.progress li{flex:1;min-width:0}
.progress button{width:100%;text-align:left;border:0;border-top:5px solid var(--line);
background:none;padding:.45rem .2rem;color:var(--soft);font-weight:600}
.progress li.done button{border-top-color:var(--green);color:var(--ink)}
.progress li.current button{border-top-color:var(--orange);color:var(--ink)}
.progress .n{display:inline-block;min-width:1.4em}
.inputgrid{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:16px;align-items:start}
.sidepanel{position:sticky;top:12px}
.sidepanel .card{margin:0}
.runbar{position:sticky;bottom:0;z-index:5;background:var(--card);border-top:2px solid var(--ink);
padding:10px 16px;display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:center}
.runbar .msg{flex:1 1 220px;font-size:.9rem;color:var(--soft)}
.runbar .msg.err{color:var(--red);font-weight:600}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:6px;overflow:hidden}
.seg label{display:flex;align-items:center;gap:.3rem;padding:.35rem .7rem;cursor:pointer}
.seg input{margin:0}
.seg label:has(input:checked){background:var(--panel);font-weight:700}
/* questions */
.q{border-top:1px solid var(--line);padding:.8rem 0}
.q:first-of-type{border-top:0}
.q .w{font-weight:600;display:block;margin-bottom:.2rem}
.q .help{font-size:.88rem;color:var(--soft);margin:.1rem 0 .4rem}
/* issue 88, family 9: the rest of a help in a fold on the help's own last line */
.helpbox{margin:.1rem 0 .4rem;font-size:.88rem;color:var(--soft);overflow-wrap:anywhere}
.helpbox>.help,.qmore,.qmore>summary{display:inline}
.qmore>summary{color:var(--blue-text);cursor:pointer;white-space:nowrap}
.qmore>summary::before{content:"\25B8\00A0"}.qmore[open]>summary::before{content:"\25BE\00A0"}
.qmore>p{margin:.3rem 0 0;max-width:var(--measure)}
@media (max-width:860px){.qmore>summary{display:inline-block;min-height:40px;padding:.55rem 0}}
.q.bad{box-shadow:inset 4px 0 0 var(--red);padding-left:10px}
.q .err{color:var(--red);font-weight:600;font-size:.9rem}
#bp-err:empty{display:none}
.q.flash{animation:flash 1.6s ease-out}
@keyframes flash{0%{background:var(--panel)}100%{background:transparent}}
.chips{display:flex;flex-wrap:wrap;gap:.4rem;border:0;margin:0;padding:0}
.chips legend{padding:0;margin-bottom:.3rem}
.chip{display:inline-flex;align-items:center;gap:.35rem;border:1px solid var(--line);
border-radius:999px;padding:.3rem .8rem;background:var(--card);cursor:pointer;min-height:36px}
.chip input{margin:0;accent-color:var(--ink)}
.chip:has(input:checked){border-color:var(--ink);background:var(--panel);font-weight:600}
.chip.unknown{border-style:dashed}
.numrow{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem}
.numrow input[type=number],.numrow input[type=text]{width:9.5rem;padding:.4rem;border:1px solid var(--line);
border-radius:5px;background:var(--card)}
.numrow input.wide{width:min(26rem,100%)}
.unit{color:var(--soft)}
.typical{font-size:.85rem;color:var(--soft)}
.badge{display:inline-block;font-size:.78rem;font-weight:700;border-radius:4px;padding:.05rem .4rem;
border:1px solid currentColor}
.badge.suggest{color:var(--amber)}
.origin{display:inline-flex;flex-wrap:wrap;gap:.2rem .6rem;font-size:.85rem;border:0;margin:.3rem 0 0;padding:0}
.origin label{display:inline-flex;gap:.25rem;align-items:center}
select{padding:.4rem;border:1px solid var(--line);border-radius:5px;background:var(--card);max-width:100%}
/* the product search: as wide as its placeholder needs, never wider than the screen */
.prodsearch{width:min(24rem,100%);padding:.4rem;border:1px solid var(--line);border-radius:5px;background:var(--card)}
details.more{border:1px solid var(--line);border-radius:8px;padding:.4rem .8rem;margin:.8rem 0;
background:var(--paper)}
details.more>summary{cursor:pointer;font-weight:700;padding:.3rem 0}
details.more h4{margin-top:.8rem;color:var(--soft)}
.listedit{width:100%;border-collapse:collapse;font-size:.92rem}
.listedit th{text-align:left;font-weight:600;color:var(--soft);font-size:.82rem;padding:.2rem}
.listedit td{padding:.2rem}
.listedit input,.listedit select{width:100%;min-width:4.5rem;padding:.3rem;border:1px solid var(--line);
border-radius:4px;background:var(--card)}
.scrollbox{overflow-x:auto;max-width:100%;position:relative}
.picks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:.4rem 0 .8rem}
.pick{display:flex;flex-direction:column;gap:.4rem;border:2px solid var(--line);border-radius:8px;
padding:10px;background:var(--card);cursor:pointer;text-align:left}
.pick svg{width:100%;height:auto;display:block}
.pick:has(input:checked){border-color:var(--ink);box-shadow:0 0 0 2px var(--orange) inset}
.pick input{position:absolute;opacity:0}
.pick:has(input:focus-visible){outline:3px solid var(--focus);outline-offset:2px}
.pick .t{font-weight:700}
.presets{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
.preset{border:2px solid var(--line);border-radius:8px;padding:10px;background:var(--card);cursor:pointer}
.preset:has(input:checked){border-color:var(--ink);box-shadow:0 0 0 2px var(--orange) inset}
.preset .t{font-weight:700;display:block}
.preset input{margin-right:.4rem}
.banner{border:1px solid var(--amber);border-left-width:5px;border-radius:6px;padding:.5rem .8rem;
margin:.6rem 0;background:var(--card)}
/* drawings */
.drawing{display:block}
.drawing .side{margin-top:.4rem}
.poslist{display:flex;flex-wrap:wrap;gap:.3rem 1.2rem}
.drawing svg{width:100%;height:auto;display:block;touch-action:none;user-select:none}
.drawing .side{font-size:.92rem}
svg text{fill:var(--ink);font-family:inherit}
svg .softtext{fill:var(--soft)}
svg .strip{fill:var(--strip);stroke:var(--strip-edge);stroke-width:1.5}
svg .roll{fill:none;stroke:var(--line);stroke-width:1;stroke-dasharray:4 3}
svg .workroll{fill:var(--card);stroke:var(--ink);stroke-width:1}
svg .rolldir path{fill:none;stroke:var(--ink);stroke-width:1.5}
svg .rolldir text{fill:var(--ink)}
svg .band{fill:var(--ink);opacity:.82;cursor:grab}
svg .band:focus{outline:none;stroke:var(--orange);stroke-width:4;opacity:1}
svg .band.drag{cursor:grabbing}
svg .bandnum circle{fill:var(--ink);stroke:var(--card);stroke-width:1.5}svg .bandnum text{fill:var(--card)}
svg .tick{stroke:var(--soft);stroke-width:1}
svg .noz{cursor:pointer}
svg .noz circle{stroke:var(--ink);stroke-width:1.5}
svg .noz.healthy circle{fill:var(--card)}
svg .noz.weak circle{fill:url(#half)}
svg .noz.blocked circle{fill:var(--ink)}
svg .noz:focus{outline:none}
svg .noz:focus circle{stroke:var(--orange);stroke-width:4}
svg .spray{fill:var(--blue);opacity:.16}
svg .spray.weak{opacity:.07}
svg .pred{fill:none;stroke-width:2}
svg .thermal{fill:none;stroke:var(--orange);stroke-width:2.2}
svg .link{stroke:var(--green);stroke-width:2;stroke-dasharray:3 2}
svg .tol{fill:var(--green);opacity:.15}
svg [tabindex]{cursor:pointer}
svg .mark:focus{outline:none}
svg .mark:focus>*:first-child{stroke:var(--ink);stroke-width:3}
.legend{list-style:none;padding:0;margin:.4rem 0;display:flex;flex-wrap:wrap;gap:.3rem 1rem;font-size:.88rem}
.legend li{display:flex;align-items:center;gap:.35rem}
.legend svg,.fig .legend svg{width:30px;height:16px;flex:none}
.tip{position:fixed;z-index:20;pointer-events:none;background:var(--ink);color:var(--paper);
padding:.3rem .55rem;border-radius:5px;font-size:.85rem;max-width:280px}
/* SPEC30 package 10: the flat-rolls line (a chip; its tooltip a short explanation) */
.flatline{margin:.4rem 0}
.flatchip{display:inline-flex;align-items:center;min-height:32px;box-sizing:border-box;cursor:help;padding:4px 12px;border:1px dashed var(--soft);border-radius:999px;color:var(--soft)}
.flatchip:focus{outline:2px solid var(--ink);outline-offset:2px}
/* SPEC30 package 12: the one-sided part under the set-up table (a long line wraps) */
.onesided{margin:.5rem 0}
.oschip{display:inline-flex;align-items:center;min-height:32px;box-sizing:border-box;max-width:100%;overflow-wrap:anywhere;cursor:help;padding:4px 12px;border:1px dashed var(--soft);border-radius:12px;color:var(--soft)}
.oschip:focus{outline:2px solid var(--ink);outline-offset:2px}
.poslist{list-style:none;padding:0;margin:.3rem 0}
.poslist li{display:flex;align-items:center;gap:.4rem;margin:.25rem 0}
.poslist input{width:6.5rem;padding:.3rem;border:1px solid var(--line);border-radius:4px;background:var(--card)}
.nozlist{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:.3rem .8rem;font-size:.88rem}
.nozlist label{display:flex;align-items:center;gap:.3rem}
.nozlist input{width:4.2rem;padding:.2rem;border:1px solid var(--line);border-radius:4px;background:var(--card)}
/* running */
.running{max-width:720px;margin:24px auto}
.spinner{width:42px;height:42px;border-radius:50%;border:5px solid var(--line);border-top-color:var(--orange);
animation:spin 1s linear infinite;flex:none}
@keyframes spin{to{transform:rotate(360deg)}}
.runhead{display:flex;gap:16px;align-items:center}
.stages{padding-left:1.2rem}
.stages li{color:var(--soft)}
.elapsed{font-size:1.6rem;font-weight:700}
/* result */
.headline{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:16px;align-items:start}
.headline .text{font-size:1.25rem;font-weight:700;line-height:1.35}
.trust{border:1px solid var(--line);border-radius:8px;padding:12px;background:var(--paper)}
.meter{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;margin:.4rem 0}
.meter span{display:block;text-align:center;font-size:.8rem;font-weight:700;padding:.35rem 0;
border:2px solid var(--line);border-radius:4px;color:var(--soft);background:var(--card)}
.meter span.on{border-color:var(--ink);color:var(--ink);background:var(--panel)}
.meter span.on::before{content:"\25B6 "}
.statusline{display:flex;gap:.5rem;align-items:flex-start;font-size:.92rem;font-weight:600;
border:1px dashed var(--soft);border-radius:6px;padding:.4rem .6rem;margin:.6rem 0 0}
.profile{display:flex;flex-wrap:wrap;gap:.4rem 1rem;align-items:flex-start;font-size:.9rem;
background:var(--panel);border-radius:6px;padding:.4rem .7rem;margin-top:.8rem}
.change{border:2px solid var(--blue);border-radius:8px;padding:.6rem .8rem;margin:.4rem 0 .8rem;background:var(--card)}
.change ul{margin:.3rem 0;padding-left:1.2rem}
.bars{display:flex;flex-direction:column;gap:2px}
.bar{display:grid;grid-template-columns:58px minmax(0,15rem) minmax(0,1fr) 3rem;gap:10px;align-items:center;
width:100%;text-align:left;border:1px solid transparent;border-radius:6px;background:none;padding:6px 4px}
.bar:hover{background:var(--panel)}
.bar[aria-expanded=true]{border-color:var(--ink);background:var(--panel)}
.bar .pic svg{width:58px;height:39px;display:block}
.bar .nm{min-width:0}
.tiebreak{margin:0 0 .4rem;padding-left:74px}
.bar .nm b{display:block;font-weight:600;line-height:1.25}
.bar .score{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
.track{position:relative;height:22px}
.track .zero{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--soft)}
.track .fill{position:absolute;top:3px;height:16px;border-radius:2px;transition:left .9s ease,width .9s ease}
.track .old{position:absolute;top:9px;height:4px;background:var(--bar-old);border-radius:2px}
.fill.s-best{background:var(--green)}
.fill.s-fits{background:var(--blue)}
.fill.s-weak{background:var(--amber)}
.fill.s-none{background:var(--line)}
.fill.s-no{background:var(--red)}
.stand{display:inline-flex;align-items:center;gap:.25rem;font-size:.85rem;font-weight:700}
.stand.s-best{color:var(--green)}.stand.s-fits{color:var(--blue)}.stand.s-weak{color:var(--amber)}
.stand.s-none{color:var(--soft)}.stand.s-no{color:var(--red)}
.axis{display:grid;grid-template-columns:58px minmax(0,15rem) minmax(0,1fr) 3rem;gap:10px;font-size:.78rem;color:var(--soft)}
.axis .ax{display:flex;justify-content:space-between}
.detail{border:2px solid var(--ink);border-radius:8px;padding:12px 14px;margin:.4rem 0 .8rem;background:var(--card)}
.detail .top{display:grid;grid-template-columns:220px minmax(0,1fr);gap:16px;align-items:start}
.detail .top svg{width:100%;height:auto}
.evid{list-style:none;padding:0;margin:.2rem 0 .8rem}
.evid li{padding:.35rem 0;border-top:1px solid var(--line)}
.evid li:first-child{border-top:0}
.evid .lab{font-weight:600}
.evid .w{font-size:.8rem;font-weight:700;color:var(--soft)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.checklist{list-style:none;padding:0;margin:0}
.checklist>li{border-top:1px solid var(--line);padding:.6rem 0}
.checklist>li:first-child{border-top:0}
.checklist .row{display:grid;grid-template-columns:minmax(0,1fr) 13rem;gap:.6rem;align-items:start}
.checklist .row>:last-child{justify-self:end;text-align:right}
@media (max-width:600px){.checklist .row{grid-template-columns:minmax(0,1fr)}.checklist .row>:last-child{justify-self:start;text-align:left}}
.inline-q{border:1px solid var(--line);border-radius:8px;padding:.4rem .8rem;margin:.5rem 0;background:var(--paper)}
.pending{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;background:var(--panel);border-radius:8px;
padding:.6rem .8rem;margin-top:.8rem}
.whatif{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.stepper{display:flex;align-items:center;gap:.3rem}
.stepper input{width:7rem;padding:.4rem;border:1px solid var(--line);border-radius:5px;background:var(--card)}
.stepper button{min-width:40px;min-height:40px;border:1px solid var(--line);border-radius:5px;background:var(--card)}
.compare{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.compare>div{min-width:0}
.fig svg{width:100%;height:auto;display:block}
.flags{list-style:none;padding:0}
.flags li{border-top:1px solid var(--line);padding:.5rem 0}
.flags li:first-child{border-top:0}
.flags li ul{margin:.2rem 0;padding-left:1.1rem;list-style:disc}.flags li li{border:0;padding:.05rem 0}
.takeaway{display:flex;flex-wrap:wrap;gap:.6rem}
/* drawer */
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(440px,100%);z-index:30;background:var(--card);
border-left:2px solid var(--ink);overflow-y:auto;padding:16px;box-shadow:-8px 0 24px rgba(0,0,0,.18)}
.drawer .runs{list-style:none;padding:0}
.drawer .runs li{border-top:1px solid var(--line);padding:.5rem 0}
.drawer .runs ul{list-style:none;padding-left:1rem;border-left:3px solid var(--line);margin:.3rem 0 0}
.runitem{width:100%;text-align:left;border:0;background:none;padding:.2rem}
.runitem:hover{background:var(--panel)}
.empty{color:var(--soft);font-style:italic}
.errorbox{border:2px solid var(--red);border-radius:8px;padding:12px;background:var(--card)}
.printonly{display:none}
@media (max-width:860px){
.inputgrid,.headline,.drawing,.detail .top,.cols,.compare{grid-template-columns:minmax(0,1fr)}
.sidepanel{position:static}
.picks{grid-template-columns:repeat(2,minmax(0,1fr))}
.bar,.axis{grid-template-columns:34px minmax(0,1fr) 2.5rem;grid-template-areas:"p n s" "t t t"}
.bar .pic{grid-area:p}.bar .nm{grid-area:n}.bar .score{grid-area:s}.bar .track{grid-area:t}
.bar .pic svg{width:34px;height:24px}
.axis{display:none}
.detail .top svg{max-width:240px}
.progress .lab{display:none}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media print{
body{background:#fff;color:#000;font-size:11pt}
:root{--ink:#000;--paper:#fff;--card:#fff;--panel:#eee;--line:#999;--soft:#333;--strip:#e8e8e8}
.topbar,.runbar,.progress,.noprint,.drawer,details:not([open])>*:not(summary),.btn,button.bar::after{display:none!important}
.printonly{display:block}
.card{border:1px solid #000;break-inside:avoid;page-break-inside:avoid;margin-bottom:8px;padding:8px}
.wrap{max-width:none;padding:0}
.headline{grid-template-columns:1fr 200px}
.fill{-webkit-print-color-adjust:exact;print-color-adjust:exact}
.fill.s-best,.fill.s-fits,.fill.s-weak,.fill.s-no,.fill.s-none{background:#fff!important;border:1.5px solid #000}
.fill.s-best{background:#000!important}
.fill.s-fits{background:repeating-linear-gradient(90deg,#000 0 2px,#fff 2px 5px)!important}
.stand{color:#000!important}
.bar{break-inside:avoid}
svg .thermal{stroke:#000}svg .link{stroke:#000}svg .tol{fill:#ccc}
}
.mini .lbl{display:none}
.detail .big .lbl,.pick .lbl{display:inline}
details.inline{display:inline}
details.inline summary{display:inline;cursor:pointer;color:var(--blue);text-decoration:underline}
svg .spray{opacity:.11}
@media print{.noprint{display:none!important}.trust details{display:block}.trust details>summary{display:none}
.trust details>*{display:block!important}.detail{display:none}}
@media (max-width:860px){.runbar{padding:8px 12px;gap:.4rem .6rem}.runbar .msg{flex-basis:100%;font-size:.82rem;order:3}
.progress .short{display:inline}.topbar{padding:10px 12px}.topbar h1{font-size:1.1rem}.topbar small,.topbar .appline{display:none}
.topbar .brand{margin-right:auto}
.wrap{padding:12px}.card{padding:12px}}
.progress .short{display:none}
@media (max-width:860px){.runbar .seg label{padding:.3rem .5rem}.runbar .btn.primary{padding:.45rem .7rem}
.runbar .msg{display:none}.runbar .msg.err{display:block}}
.bar.changed{box-shadow:inset 5px 0 0 var(--orange);background:var(--paper)}
@media (max-width:860px){.bar,.axis{grid-template-columns:34px minmax(0,1fr) 3.4rem}}
.evid .vw{font-weight:700}.evid .vw.ok{color:var(--green)}.evid .vw.no{color:var(--red)}
.evsub{margin:.2rem 0 0;padding-left:1.1rem}.evsub li{border:0;padding:.05rem 0}
@page{size:A4;margin:11mm}
@media print{body{font-size:9.5pt;line-height:1.35}.pr-hide,.howto,.howbox,.rowscav,.profile details,.trust .meter+p{display:none!important}
.card{padding:6px 8px;margin-bottom:6px}.card h2{font-size:11pt;margin-bottom:2px}
.headline .text{font-size:12pt}.statusline{padding:2px 6px;margin-top:4px}
.bar{padding:1px 2px;grid-template-columns:30px minmax(0,13rem) minmax(0,1fr) 2.2rem}
.bar .pic svg{width:30px;height:20px}.axis{grid-template-columns:30px minmax(0,13rem) minmax(0,1fr) 2.2rem}
.track{height:12px}.track .fill{top:1px;height:10px}
.fig svg,#shortlist,.legend{break-inside:avoid;page-break-inside:avoid}
.fig{max-width:82%}.legend{font-size:8pt}.checklist>li{padding:2px 0}
.trust{padding:6px}.trust ul{margin:2px 0;padding-left:1rem}
.screening-note{margin:2px 0}h3{font-size:10pt;margin:4px 0 2px}}
@media print{.headline{display:grid!important;grid-template-columns:minmax(0,1fr) 190px!important}
.bar,.axis{display:grid!important;grid-template-columns:30px minmax(0,12rem) minmax(0,1fr) 2.2rem!important;grid-template-areas:none!important}
.bar .pic,.bar .nm,.bar .score,.bar .track{grid-area:auto!important}
.bar .nm b{display:inline;font-size:9pt}.bar .stand{font-size:8pt;margin-left:.3rem}
.trust details summary{display:none}.trust .small{font-size:8pt}}
@media print{#shortlist details.more,.fig+.legend+details,.trust details details{display:none!important}
.fig{max-width:68%}.legend{gap:0 .6rem}.headline p{margin:2px 0}.card>h2{margin:0}}
@media print{.bar,.axis{grid-template-columns:24px minmax(0,19rem) minmax(0,1fr) 2rem!important;gap:6px!important}
.bar .pic svg{width:24px;height:16px}.bar{padding:0 2px!important}.bars{gap:0}
.statusline{font-size:8.5pt}.flags,.cols{display:none}}
@media print{.fig{max-width:58%}.card ul.small{font-size:8pt;margin:0;padding-left:1rem}
.card ul.small li{margin:0}.legend{font-size:7.5pt;margin:2px 0}.checklist{font-size:8.5pt}
.trust{font-size:8.5pt}.headline .text{font-size:11pt}}
@media print{.fig{max-width:52%}.checklist>li{padding:0;border:0}.card{margin-bottom:4px}
.wrap>p.printonly{margin:0 0 4px}.screening-note{font-size:8.5pt}}
.notice{border-left:4px solid var(--amber);background:var(--paper);padding:.35rem .6rem;margin:.4rem 0;font-size:.92rem}
.notice.reset{border-left-color:var(--blue);font-weight:600}
.stale svg,.stale .legend{opacity:.45}
.stale-note{border-left:4px solid var(--amber);padding:.3rem .6rem;margin:.3rem 0;font-size:.92rem}
[data-view="nozzles"].busy svg{cursor:progress}
.noz .valve{fill:none;stroke:var(--blue);stroke-width:1.5;stroke-dasharray:2 2}
.notice.moved{border-left-color:var(--blue)}
.notice-slot:empty{display:none}
.zones line{stroke:var(--blue);stroke-width:1.2;stroke-dasharray:3 3}
.warnline{border-left:4px solid var(--amber);padding:.3rem .6rem;margin:.5rem 0}
@media print{#shapemeter{display:none!important}.smprint{--blue:#000;--orange:#666;--orange-text:#000;--purple:#333}.stripcard{display:flow-root}.smprint{display:block!important;float:right;width:44%;margin:0 0 2px 8px}.smprint-h,.smprint-w{font-size:7.5pt;margin:0;line-height:1.25}.smprint svg{width:100%;height:auto}}
/* add-on area of step 3: one line per group, filled state, clear in one action */
.addons{border:1px solid var(--line);border-radius:8px;margin:1rem 0;padding:.2rem .8rem;background:var(--card)}
.addons>summary{cursor:pointer;padding:.6rem 0;font-weight:700}
.addons .a-title{font-size:1.05rem}
.groups{list-style:none;margin:.2rem 0 .6rem;padding:0}
.addon-group{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:start;border-top:1px solid var(--line)}
.addon-group>details>summary{cursor:pointer;padding:.55rem 0;display:flex;flex-wrap:wrap;gap:.2rem .8rem;align-items:baseline}
.addon-group .g-title{font-weight:600}
.g-state{font-size:.9rem}.g-state.empty{color:var(--soft-text,var(--soft))}.g-state.filled{color:var(--ink)}
.g-clear{margin-top:.45rem}
/* the one add-on card pattern */
.addon .takeaway-line{font-size:1.05rem;margin:.2rem 0 .6rem}
.quietline{margin:.4rem 0 1rem}
.term{text-decoration:underline dotted;text-underline-offset:3px;cursor:help}
/* charts: colour plus shape and dash; both themes through the palette tokens */
/* series colours come from the chart spec (blue, orange, purple: one meaning each); references
   and ranges are neutral; the legend draws each mark with the chart's own drawing */
.interval{stroke-width:2.5}
.ref{stroke:var(--soft);stroke-width:1.6;stroke-dasharray:5 4;fill:none}
svg .axis-title{fill:var(--ink)}
.grid{stroke:var(--line);stroke-width:.6;opacity:.6}
.hbar{fill:var(--blue)}.hbar.low{fill:var(--orange)}
.addon-group>details>summary{list-style:none}.addon-group>details>summary::-webkit-details-marker{display:none}
.addon-group>details>summary::before{content:'▸';display:inline-block;width:1em;color:var(--soft-text,var(--ink))}
.addon-group>details[open]>summary::before{content:'▾'}
.addon-group>details>summary:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
@media (max-width:600px){.addon-group>details>summary{display:grid;grid-template-columns:1.2em minmax(0,1fr);gap:.1rem 0;align-items:baseline}
.addon-group>details>summary>[data-view]{grid-column:2}}
/* the add-on cards under one heading per input group, and the index near the top */
.addon-index{margin:.2rem 0 1rem;padding:.5rem .8rem;border:1px solid var(--line);border-radius:8px;background:var(--card);line-height:1.9}
.addon-index a{color:var(--blue);overflow-wrap:anywhere}
.addon-section>summary{cursor:pointer;list-style:none;display:grid;grid-template-columns:1.2em minmax(0,1fr);gap:0 .2rem;align-items:baseline}
.addon-section>summary::-webkit-details-marker{display:none}
.addon-section>summary::before{content:'▸';grid-row:1/3}.addon-section[open]>summary::before{content:'▾'}
.addon-section>summary .s-title{font-weight:700;font-size:1.1rem}
.addon-section>summary .s-line{grid-column:2;color:var(--soft-text,var(--soft));font-size:.95rem}
.addon-section>summary:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.addon-section>.card.addon{box-shadow:none;margin:.8rem 0 0}
.valve-bracket{fill:none;stroke:var(--soft);stroke-width:1.4}
/* SPEC30 package 12: where the spray header is fed (an arrow and short words) */
.feedarrow{fill:none;stroke:var(--ink);stroke-width:1.5}
.feedmark text{fill:var(--ink)}
.feedbox{fill:transparent;stroke:none}
.headline .addon-index{margin:.6rem 0 0}
.addon-index .ai-row{margin:0}
@media print{.lpprint{display:block!important;clear:both;margin-top:4px}.lpprint svg{width:60%;height:auto}}
@media print{.checklist .row{display:flex;flex-wrap:wrap;justify-content:space-between}}
/* SPEC23 package 11: the mill data sheet grid, the spray rows and the roll outline */
.rowband{fill:var(--line);opacity:.18}
svg .colhead{fill:var(--ink)}
.rownoz{fill:var(--card);stroke:var(--blue);stroke-width:1.4}.rownoz.on{fill:var(--blue)}
.rownoz:focus-visible{outline:none;stroke:var(--focus);stroke-width:3}
svg .bearing{fill:var(--card);stroke:var(--ink);stroke-width:1.6}
svg .bender{fill:none;stroke:var(--orange);stroke-width:2.4}
@media print{.p3print{display:block!important;break-inside:avoid}.p3print svg{width:70%;height:auto}}
.addon-section[open]>summary .s-line{display:none}
.subhead{margin:1.1rem 0 .2rem;padding-top:.5rem;border-top:1px solid var(--line);font-weight:700;font-size:.95rem;color:var(--soft-text,var(--ink))}
.meaning{margin:.5rem 0;padding:.4rem .8rem;border:1px solid var(--line);border-radius:8px;background:var(--card)}
.meaning-h{margin:.1rem 0 .2rem;font-weight:700}.meaning ul{margin:.1rem 0 .2rem;padding-left:1.2rem}
/* SPEC24 package 10: the front screen and the set-up path. Status colours as the report's
   set-up part (word, mark and colour from one status); both themes */
:root{--ok:#166534;--ok-bg:#dcfce7;--cl:#854d0e;--cl-bg:#fef3c7;--out:#991b1b;--out-bg:#fee2e2;
--dep:#9a3412;--dep-bg:#ffedd5;--na:#374151;--na-bg:#eceff3;--more:#1d4ed8;--less:#c2410c;
--free:#0e7490;--end:#b45309;--track:#d5dbe5;--now:#111827;--ends:#fff7ed;--ends-line:#d97706}
@media (prefers-color-scheme:dark){:root{--ok:#86efac;--ok-bg:#0d2a19;--cl:#fcd34d;--cl-bg:#33270a;
--out:#fca5a5;--out-bg:#3a1414;--dep:#fdba74;--dep-bg:#3a1f0b;--na:#d1d8e3;--na-bg:#242c39;
--more:#7fb0ff;--less:#ff9a62;--free:#5fd4e6;--end:#fbbf24;--track:#465163;--now:#f3f4f6;
--ends:#2a1d0c;--ends-line:#b77412}}
.front{max-width:1180px}
.front-lead{font-size:1.1rem;max-width:56rem;margin:.5rem 0 .2rem;text-wrap:pretty}
.front-q{font-size:1.45rem;margin:.9rem 0 .6rem}
.ways{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:16px;margin:.4rem 0 .8rem}
.way{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:10px;
padding:16px 18px;background:var(--card);min-width:0}
.way[aria-current=true]{border-color:var(--ink)}
.wayhead{display:flex;gap:16px;align-items:flex-start;justify-content:space-between}
.wayhead svg{flex:none;width:112px;height:auto;display:block;margin-top:.15rem}
.way .t{font-size:1.2rem;margin:0}.way .s{color:var(--soft);margin:.25rem 0 0;text-wrap:pretty}
.wayh{margin:.75rem 0 .3rem;font-size:.86rem;font-weight:600;color:var(--soft)}
.wayrow{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.waykind{text-align:left;padding:.35rem .75rem;min-height:52px;background:var(--paper);line-height:1.3}
.waykind .wk{display:block;font-weight:600}.waykind .wkh{display:block;font-size:.84rem;color:var(--soft)}
.waykind:hover{border-color:var(--ink)}.waykind[aria-current=true]{border-color:var(--ink);box-shadow:0 0 0 1px var(--ink) inset}
.waycovers{margin:0;padding:0;list-style:none}
.waycovers li{border-top:1px solid var(--line);padding:.68rem 0}
.waycovers li:first-child{border-top:0}
.waygo{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .9rem;margin:auto 0 0;padding-top:1rem}
.wayline{margin:0 0 .4rem;display:flex;flex-wrap:wrap;gap:.2rem .6rem;align-items:baseline}
.need{display:inline-block;margin-left:.5rem;font-size:.78rem;font-weight:700;color:var(--out);
border:1px solid currentColor;border-radius:4px;padding:0 .35rem}
.need.quiet{color:var(--soft);font-weight:600}
.setup-targets{border-width:2px}
.st,.cnt,.ws{display:inline-flex;align-items:center;gap:.3em;font-size:.8rem;line-height:1.25;
padding:.08rem .4rem;border-radius:4px;border:1px solid currentColor;margin:0 .35rem .15rem 0;
font-weight:600;white-space:normal;vertical-align:baseline}
.mk{flex:none;fill:currentColor;stroke:none}.mk .k,.mk .k2,.mk .k3{fill:none;stroke-width:1.6;stroke-linecap:round}
.mk .k{stroke:var(--card)}.mk .k2,.mk .k3{stroke:currentColor}.mk .o{fill:none;stroke:currentColor;stroke-width:1.5}
.mk .d{stroke-dasharray:2 1.6}.mk .dd{stroke-dasharray:1.5 1.5}
.k-within{color:var(--ok);background:var(--ok-bg)}.k-close{color:var(--cl);background:var(--cl-bg)}
.k-outside{color:var(--out);background:var(--out-bg)}.k-depends{color:var(--dep);background:var(--dep-bg)}
.k-not_assessed,.k-no_comparison,.k-state{color:var(--na);background:var(--na-bg)}.k-no_comparison{border-style:dashed}
.ws{color:var(--na);background:var(--na-bg)}.ws.w-free{color:var(--free)}
.ws.w-end,.ws.w-bracket{color:var(--cl);background:var(--cl-bg)}.ws.w-gap{border-style:dashed}
.ws.w-none{border-style:dotted}.ws.w-out{color:var(--out);background:var(--out-bg)}
.og{font-size:.75rem;padding:0 .35rem;border-radius:4px;border:1px solid var(--line);color:var(--soft);white-space:nowrap;cursor:help}
.og-computed,.og-tool_threshold{border-style:dashed}
.tag{font-size:.75rem;padding:0 .35rem;border-radius:4px;background:var(--panel);color:var(--soft);
border:1px solid var(--line);white-space:nowrap;font-weight:400}
.cond{display:block;font-size:.82rem;color:var(--soft);margin-top:.1rem}
.setup-top .eyebrow{margin:0;font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;color:var(--soft);font-weight:700}
.setup-top h2{font-size:1.35rem;margin:.1rem 0 .4rem}
.setup-top .stmt{font-weight:700;border-left:4px solid var(--orange);padding:.15rem .6rem;margin:.4rem 0}
.setup-top .headline-s{font-size:1.1rem;font-weight:600;line-height:1.4;margin:.5rem 0}
.setup-top .headline-s .st{vertical-align:-2px}
.setup-top .route{color:var(--soft)}
.setup-top .lab2{font-weight:700;margin:.6rem 0 .2rem;color:var(--ink)}
.sum{list-style:none;padding:0;margin:.2rem 0 .4rem}.sum li{margin:.25rem 0}
.sum .btn.link{font-weight:700;margin-right:.3rem}
.legend2{font-size:.85rem;margin:.5rem 0 0}
.passtabs{display:flex;flex-wrap:wrap;gap:6px;margin:.4rem 0 .8rem}
.ptab{display:flex;flex-direction:column;align-items:flex-start;gap:.2rem;border:1px solid var(--line);border-radius:8px;
background:var(--card);padding:.35rem .6rem;min-width:4.6rem;min-height:44px}
.ptab.on{border:2px solid var(--ink);background:var(--panel)}
.ptab .pt{font-weight:700}.ptab .pc{display:flex;flex-wrap:wrap;gap:2px}.ptab .cnt{font-size:.72rem;margin:0;padding:0 .25rem}
.passbody .pname{margin:.2rem 0 .3rem}
.setup-card .takeaway-line{font-size:1.02rem}
.scalehead{display:grid;grid-template-columns:minmax(0,1fr) 200px minmax(0,1.15fr) 5rem;gap:12px;font-size:.75rem;color:var(--soft);margin:.6rem 0 .1rem}
.scalehead .scl{display:flex;justify-content:space-between;width:200px}
.grp{margin:.9rem 0 .2rem;font-size:.82rem;text-transform:uppercase;letter-spacing:.04em;color:var(--soft)}
.srows{list-style:none;padding:0;margin:0}
.srow{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 200px minmax(0,1.15fr) 5rem;gap:.2rem 12px;align-items:center;
border-top:1px solid var(--line);padding:.15rem 0}
.srow .s1 .nm{font-weight:600}
.srow .s2{display:block;outline-offset:2px}.srow .s3{font-size:.9rem}
.srow .s3 .vl,.srow .s3 .lm{font-weight:600}
.srow .rdet{grid-column:1/-1;margin:0}.srow .rdet>summary{font-size:.8rem;color:var(--blue);cursor:pointer}
.srow .rdet[open]{background:var(--paper);border-radius:6px;padding:.2rem .6rem}.srow .rdet p{font-size:.86rem;margin:.3rem 0}.srow .rfull p{margin:.1rem 0}
.mbar2{width:200px;height:20px;display:block}
.mbar2 .trk{fill:var(--track)}.mbar2 .lim{stroke:var(--now);stroke-width:1.5}
.mbar2 .seg.k-within{fill:var(--ok)}.mbar2 .seg.k-close{fill:var(--cl)}.mbar2 .seg.k-outside{fill:var(--out)}.mbar2 .seg.k-depends{fill:var(--dep)}.mbar2 .seg.k-state{fill:var(--na)}
.mbar2 .seg2{opacity:.38}.mbar2 .seg2.k-within{fill:var(--ok)}.mbar2 .seg2.k-close{fill:var(--cl)}.mbar2 .seg2.k-outside{fill:var(--out)}.mbar2 .seg2.k-depends{fill:var(--dep)}.mbar2 .seg2.k-state{fill:var(--na)}
.mbar2 .beyond{fill:var(--ink);font-weight:700}
.nobar{display:block;font-style:italic}
.cannot{margin:.9rem 0 .2rem;border-top:1px solid var(--line);padding-top:.4rem}
.cannot p{margin:.2rem 0}
.cs{margin:.15rem 0}.cs>summary{cursor:pointer;font-size:.92rem}.cs>summary .st{padding:.05rem .2rem}.cs ul{margin:.2rem 0 .4rem}
.offer{border:2px dashed var(--line)}
.ends{border:1px solid var(--ends-line);background:var(--ends);padding:.4rem .8rem;border-radius:6px;margin:.6rem 0}
.ends p{margin:.2rem 0}
.outlist{padding-left:0;list-style:none}.outlist li{margin:.35rem 0}
.mv{border-top:1px solid var(--line);padding:.4rem 0}.mvh{margin:.2rem 0}.mvh .cond{display:inline;margin-left:.4rem}
.mvl{list-style:none;padding:0;margin:.2rem 0}
.mvl li{display:grid;grid-template-columns:150px minmax(0,1fr);gap:.1rem 12px;align-items:start;padding:.25rem 0}
.mvg{display:flex;gap:.4rem;align-items:center;padding-top:.2rem}
.apart{margin:.1rem 0 .2rem}.apart>summary{font-size:.82rem;color:var(--blue);cursor:pointer}
.arrow{flex:none}.arrow.up{fill:var(--more)}.arrow.down{fill:var(--less)}
.dir-up{color:var(--more)}.dir-down{color:var(--less)}
.mvbar{width:120px;height:12px;display:block;flex:none}.mvbar .more{fill:var(--more)}.mvbar .less{fill:var(--less)}.mvbar .lim{stroke:var(--now);stroke-width:1}
.sline{margin:.15rem 0}.outlist .cond{margin:.1rem 0}
.sfold{margin:.1rem 0}.sfold>summary{font-size:.8rem;color:var(--blue);cursor:pointer}.sfold p{font-size:.86rem;margin:.25rem 0}
.mvw .sfold:not([open]){display:inline-block;margin:0 0 0 .5rem}
.tag.chg{background:transparent;border:1px solid var(--cl);color:var(--ink);font-weight:600}
.sfold[open]{background:var(--paper);border-radius:6px;padding:.2rem .6rem}
.more li p{margin:.15rem 0}
.wout{font-size:.92rem}
.wsets{display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:10px;margin:.6rem 0}
.wset{border:1px solid var(--line);border-radius:8px;padding:.5rem .7rem;background:var(--card)}
.wset.na{background:var(--paper)}
.wsh{margin:.1rem 0 .3rem}.wsh .now{font-size:.85rem;color:var(--soft);margin-left:.3rem}
.wrow{border-top:1px dashed var(--line);padding:.3rem 0}.wrow:first-of-type{border-top:0}
.endname{margin:.1rem 0;font-weight:600;font-size:.88rem}
.wfig{max-width:240px}
.wbar2{width:100%;max-width:240px;height:26px;display:block}
.wbar2 .track{fill:var(--track)}.wbar2 .now{stroke:var(--now);stroke-width:2}
.wbar2 .seg.free{fill:var(--free)}.wbar2 .seg.end,.wbar2 .seg.bracket{fill:var(--end)}
.wbar2 .seg.bracket2{fill:var(--end);opacity:.35}.wbar2 .stop{stroke:var(--now);stroke-width:2}
.wscale{display:flex;justify-content:space-between;max-width:240px}
.wdirs{list-style:none;padding:0;margin:.2rem 0}.wdirs li{margin:.2rem 0;font-size:.9rem}
.wdirs .dir{font-weight:700;display:inline-block;min-width:3.6em}
.wlg li{margin:.25rem 0}
@media (max-width:860px){
.ways{grid-template-columns:minmax(0,1fr)}
.srow{grid-template-columns:minmax(0,1fr)}
.scalehead{display:none}
.mbar2{width:100%;max-width:320px}
.wsets{grid-template-columns:minmax(0,1fr)}
.mvl li{grid-template-columns:84px minmax(0,1fr);gap:.1rem 8px}.mvbar{width:62px}
.front-q{font-size:1.35rem}
.passtabs{display:grid;grid-template-columns:repeat(auto-fit,minmax(58px,1fr));gap:4px}
.ptab{min-width:0;padding:.3rem .3rem;align-items:center}.ptab .pc{justify-content:center}
.ptab .cnt{font-size:.68rem;padding:0 .15rem;gap:.15em}
}
@media print{.setup-result .fric .rdet,.setup-result details.more{display:none}
.srow .rdet>:not(.rfull,.thin,.ends2,.noise){display:none}}
.setup-targets>summary .g-state{font-weight:400;font-size:.9rem}
/* SPEC24 package 10 review: a heading focused by script shows no ring (keyboard focus on the
   cards stays visible); the phone step names; the route control on one line; a list question on
   the phone as one block per entry with labelled fields */
.front-q:focus,.setup-top h2[tabindex="-1"]:focus{outline:none}
.nowrap{white-space:nowrap}
.listedit .rmw{display:none}.listedit td.ldel .btn{padding:.3rem .55rem;min-height:34px}
.ispass{white-space:nowrap;font-weight:700;font-size:.85rem;color:var(--ok)}
@media (max-width:860px){.progress .short{display:inline}}
@media (max-width:600px){
.scrollbox:has(.listedit){overflow-x:visible}
.listedit thead{display:none}
.listedit,.listedit tbody{display:block;width:100%}
.listedit tr{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.35rem .7rem;
border:1px solid var(--line);border-radius:8px;padding:.5rem .6rem;margin:.5rem 0;background:var(--card)}
.listedit td{display:block;padding:0;min-width:0}
.listedit td[data-label]::before{content:attr(data-label);display:block;font-size:.76rem;color:var(--soft);line-height:1.2;margin-bottom:.1rem}
.listedit td.lname{grid-column:1/-1;order:0}
.listedit td.lname input{font-weight:700}
.listedit td.lact{order:1;align-self:center}
.listedit td.ldel{order:1;justify-self:end}
.listedit td.lf{order:2}
.listedit .rmw{display:inline}
.listedit input,.listedit select{min-width:0}
}
/* SPEC25 package 9: the folds of "Your mill" on the set-up path and the card "Along the coil" */
.setup-fold{margin-top:.6rem}.setup-fold .subhead{font-weight:700;margin:.9rem 0 .2rem;color:var(--soft);
font-size:.82rem;text-transform:uppercase;letter-spacing:.04em}
.setup-fold>summary .g-state{font-weight:400;font-size:.9rem}
:root{--ac-line:var(--more)}
.k-computed{color:var(--blue);background:var(--panel)}
.along .stmt{font-weight:700;border-left:4px solid var(--orange);padding:.15rem .6rem;margin:.4rem 0}
.acl{list-style:none;padding:0;margin:.3rem 0 .6rem}
.acrow{border-top:1px solid var(--line)}.acrow:last-child{border-bottom:1px solid var(--line)}
.acdet>summary{display:grid;grid-template-columns:minmax(12rem,15rem) minmax(0,1fr);gap:.2rem 12px;align-items:start;
padding:.5rem .2rem;cursor:pointer;list-style:none}
.acdet>summary::-webkit-details-marker{display:none}
.acdet>summary .acs1{display:flex;flex-direction:column;align-items:flex-start;gap:.15rem}
.acdet>summary .acs1 b::after{content:" ▸";color:var(--blue);font-weight:400}
.acdet[open]>summary .acs1 b::after{content:" ▾"}
.acdet>summary .act{font-size:.93rem;overflow-wrap:anywhere}
.acbody{background:var(--paper);border-radius:6px;padding:.3rem .7rem .5rem;margin:0 0 .5rem;font-size:.9rem;overflow-wrap:anywhere}
.acbody ul{margin:.3rem 0;padding-left:1.1rem}.acblk{margin:.5rem 0}.acbt{font-weight:700;margin:.4rem 0 .2rem}
.acneeds{list-style:none;padding:0!important}.acneeds li{margin:.2rem 0;font-weight:600}
.actabw{max-width:100%}
.actab{border-collapse:collapse;width:100%;font-size:.84rem;margin:.3rem 0}
.actab th,.actab td{border-bottom:1px solid var(--line);padding:.25rem .4rem;text-align:left;vertical-align:top}
.actab th{font-size:.78rem;color:var(--soft);font-weight:600}
.acch{margin:1.1rem 0 .3rem}
.acfig{margin:.3rem 0 .8rem}
.acnot{font-size:.92rem;border-left:3px dashed var(--line);padding:.1rem .6rem}
.oos{border:1px dashed var(--line);border-radius:6px;padding:.2rem .8rem;margin:.8rem 0 0}.oos p{margin:.3rem 0}
@media (max-width:860px){
.acdet>summary{grid-template-columns:minmax(0,1fr)}
.acdet:not([open])>summary .act{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;line-clamp:3;overflow:hidden}
.actab thead{display:none}.actab,.actab tbody,.actab tr,.actab td{display:block;width:100%}
.actab tr{border:1px solid var(--line);border-radius:8px;padding:.35rem .5rem;margin:.4rem 0;background:var(--card)}
.actab td{border:0;padding:.1rem 0}
.actab td::before{content:attr(data-label);display:block;font-size:.74rem;color:var(--soft);line-height:1.2}
}
.actd{margin:.2rem 0}.actd>summary{font-size:.84rem;color:var(--blue);cursor:pointer}
/* SPEC26 package 3: the route with roll forces. The field labels carry the first sentence of
   their hint as a tooltip; the phone block labels its fields with the same element; the
   estimate action and its mark sit inside the flow-stress field's cell */
.listedit .flab{display:none}
.flabt{border-bottom:1px dotted currentColor;cursor:help}
.badge.est{color:var(--amber);margin-top:.15rem;font-weight:600}
.badge.fromforce{color:var(--blue)}
.listedit .estact{font-size:.8rem;padding:.1rem 0;min-height:0;text-align:left;line-height:1.2;white-space:normal}
.routeedit input{min-width:3.6rem}
.estbox{border-left:4px solid var(--amber);background:var(--paper);padding:.4rem .7rem;margin:.6rem 0}
.estbox p{margin:.25rem 0}.estbox details{margin:.2rem 0}
.colhints dl{margin:.3rem 0;font-size:.88rem}.colhints dt{font-weight:700;margin-top:.45rem}
.colhints dd{margin:.1rem 0 0 0;color:var(--ink)}
.fric{border-left:4px solid var(--blue);padding:.2rem .7rem;margin:.4rem 0 .7rem}
.fric .fl1{font-weight:700;margin:.15rem 0}.fric .fl2{font-size:.88rem;color:var(--soft);margin:.15rem 0}
.tag.rests{background:transparent;border:1px dashed var(--soft)}
.ends2 p{margin:.1rem 0;font-size:.85rem;display:flex;gap:.35rem;align-items:flex-start}
.ends2 .mk{flex:none;margin-top:.2rem}
.fcompact{display:block;font-size:.82rem;color:var(--soft);margin-left:1.4rem}
.estbanner p{margin:.2rem 0}
.flines{margin:.4rem 0;padding-left:1.1rem;font-size:.92rem}.flines li{margin:.2rem 0}
@media (max-width:600px){
.listedit .flab{display:block;font-size:.76rem;color:var(--soft);line-height:1.2;margin-bottom:.1rem}
.listedit .flabt{border-bottom:0}
.routeedit input{min-width:0}
}
.fric .rdet p{font-size:.88rem;margin:.3rem 0}
/* the fold's title sits at the end of the row's line and stays there; its text opens below */
@media screen and (min-width:861px){.srow .rdet>summary{position:absolute;top:.4rem;right:0;white-space:nowrap}
.srow .rdet:not([open]){position:absolute;right:0;top:0}}
/* interface review package 2: the result's sticky bar (one row; on a phone 44 px, its chips scroll
   sideways, never the page), the trust panel after the shortlist on a phone, the shorter screen
   sentences and their folds; print opens the notes */
.resbar{position:sticky;top:0;z-index:6;display:flex;align-items:center;gap:.5rem;background:var(--card);
border:1px solid var(--line);border-top:0;border-bottom:2px solid var(--ink);border-radius:0 0 8px 8px;
padding:6px 8px;margin:-16px 0 16px;min-height:54px}
.rb-chips{display:flex;align-items:center;gap:.4rem;flex:1 1 auto;min-width:0;overflow-x:auto;scrollbar-width:thin;padding:2px}
.rb-chip{display:inline-flex;align-items:center;flex:none;white-space:nowrap;min-height:40px;padding:.3rem .85rem;
border:1px solid var(--line);border-radius:999px;color:var(--ink);text-decoration:none;background:var(--paper);font-size:.92rem}
.rb-chip:hover{border-color:var(--soft);background:var(--panel)}
.rb-chip:focus-visible{outline-offset:-4px}
.resbar .btn{flex:none;white-space:nowrap}
.result section[id],.result details[id],.result li[id],.result #friction-ends{scroll-margin-top:70px}
.result h2[tabindex="-1"]:focus:not(:focus-visible){outline:none}
.trust-phone{display:none}
.headline .hrest{font-size:1rem;font-weight:400;line-height:1.45;margin:.2rem 0 .5rem}
.tag.done{color:var(--ok);background:var(--ok-bg);border-color:currentColor;font-weight:600}
.checklist li.answered .fct{color:var(--soft)}
.inline-q .pending{margin:.5rem 0 .3rem}.pending .pbtns{display:flex;flex-wrap:wrap;gap:.5rem}
.pending.idle{background:none;padding:.2rem 0}
.change .cline{margin:.1rem 0 .2rem}.change .cmore{margin:.2rem 0 .4rem}.change .cmore>summary{cursor:pointer;color:var(--blue)}
.setup-top .hcond{margin:-.3rem 0 .5rem}
.setup-top details.rtl,.setup-top details.marks{margin:.35rem 0}
.setup-top details.rtl>summary,.setup-top details.marks>summary{cursor:pointer;color:var(--soft);font-weight:600}
.notesfold>summary,.rtl>summary,.marks>summary,.cmore>summary,[data-more-add]>summary,.offer details>summary,.along details.more>summary{min-height:40px;padding:.45rem 0}
.acbody .aclong{margin:.35rem 0 .2rem;font-size:.92rem}
.endsref{margin:.4rem 0}
.banner .backres{margin-left:.4rem}
@media (max-width:860px){
.resbar{margin:-12px -12px 12px;border-radius:0;border-left:0;border-right:0;padding:2px 6px;height:44px;min-height:44px;gap:.3rem}
.resbar .btn{min-height:40px;padding:.25rem .55rem;font-size:.88rem}
.rb-chip{min-height:40px;padding:.2rem .65rem;font-size:.88rem}
.rb-chips{gap:.3rem;padding:0}
.result section[id],.result details[id],.result li[id],.result #friction-ends{scroll-margin-top:56px}
.trustwrap.trust-top{display:none}.trust-phone{display:block}
}
@media print{.resbar,.trust-phone{display:none!important}details.notesfold:not([open])>*:not(summary){display:block!important}}
/* review round 2 of package 2: the chip strip fades out at its right edge while more chips
   follow (a mask: the same in both themes; "Report" stays outside it); the notes fold's groups */
.rb-chips.more{-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 36px),transparent);
mask-image:linear-gradient(to right,#000 calc(100% - 36px),transparent)}
.notesfold .nfh{margin:.7rem 0 .1rem;font-size:.82rem;text-transform:uppercase;letter-spacing:.04em;color:var(--soft)}
/* interface review package 3: waiting for a run (expected time, bar, folded detail), the mark on
   "Previous runs" and the notice when a run is done, the worked examples under the front cards,
   the starting point as one line, the question asked before answers are replaced, the red mark
   on a step, "Next" as the main action of the run bar */
.waitbar{height:12px;max-width:520px;margin:.2rem 0 .3rem;background:var(--panel);border:1px solid var(--line);border-radius:6px;overflow:hidden}
.waitbar .wb-fill{height:100%;width:0;background:var(--orange);transition:width .7s linear}
.waitbar.late .wb-fill{background:var(--amber)}
.wb-text{margin:.1rem 0 .7rem;font-size:.95rem}
.lofold{margin:.3rem 0 .6rem}.lofold>summary{cursor:pointer;color:var(--soft);font-weight:600;min-height:40px;padding:.45rem 0}
.lofold ul{margin:.2rem 0 .4rem;padding-left:1.2rem}
.prevbtn .runmark{margin-left:.15rem;font-size:.78rem;font-weight:600;line-height:1.2;padding:.1rem .5rem;border-radius:999px;border:1px solid currentColor;white-space:nowrap}
.prevbtn .runmark.on{color:var(--orange-text);background:var(--cl-bg)}
.prevbtn .runmark.done{color:var(--ok);background:var(--ok-bg)}
.donenote{display:none;position:fixed;right:16px;z-index:40;max-width:440px;background:var(--card);color:var(--ink);
border:1px solid var(--line);border-left:5px solid var(--ok);border-radius:8px;padding:.6rem .8rem;box-shadow:0 6px 24px rgba(0,0,0,.22)}
.donenote.on{display:block}
.donenote p{margin:0;display:flex;flex-wrap:wrap;align-items:center;gap:.5rem .8rem}
.donenote .nbtns{display:flex;gap:.5rem;flex-wrap:wrap}
.front-ex{margin:.2rem 0 1rem;display:flex;flex-wrap:wrap;align-items:baseline;gap:0 .4rem}
.front-ex .exlink{min-height:40px;padding:.2rem .15rem;font-size:1rem;text-align:left}
.front-ex .exlink:focus-visible{outline-offset:-2px}
.front-ex .exlist{flex:1 1 18rem;min-width:0;overflow-x:clip}
.front-ex .exrow{display:flex;flex-wrap:wrap;align-items:center;margin-left:-1.4em}
.front-ex .exitem{display:inline-flex;align-items:center;min-width:0}
.front-ex .exitem::before{content:'·';content:'·' / '';flex:none;width:1.4em;text-align:center;color:var(--soft)}
.startline{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .7rem;margin:.2rem 0 .6rem}
.startline .w{font-weight:700}
.startline select{min-height:40px;padding:.3rem .5rem;border:1px solid var(--line);border-radius:6px;background:var(--card);max-width:100%}
dialog.ask{background:var(--card);color:var(--ink);border:1px solid var(--line);border-top:4px solid var(--amber);border-radius:8px;
padding:1rem 1.1rem;max-width:min(440px,calc(100% - 32px))}
dialog.ask::backdrop{background:rgba(0,0,0,.45)}
dialog.ask p{margin:0 0 .9rem;font-weight:600}
dialog.ask .askbtns{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:.6rem}
.progress li.bad button{border-top-color:var(--red);color:var(--ink)}
.progress .stepbad{display:inline-flex;align-items:center;justify-content:center;margin-left:.35rem;width:1.2em;height:1.2em;
border-radius:50%;background:var(--red);color:var(--card);font-size:.8rem;font-weight:700;vertical-align:.05em}
.progress .stepbad[hidden]{display:none}
.runbar .nx-short{display:none}
.runbar .msg .errlink{color:var(--red);font-weight:600;padding:0;min-height:0}
@media (max-width:860px){
.runbar .nx-long{display:none}.runbar .nx-short{display:inline}
.donenote{left:12px;right:12px;max-width:none}
.runbar{gap:.4rem .4rem}.runbar .seg label{padding:.3rem .4rem}
.runbar .nextbtn,.runbar #runbtn{padding:.45rem .55rem}
.front-ex{font-size:.95rem}
.wayhead svg{display:none}
}
@media print{.donenote,.prevbtn .runmark{display:none!important}}
/* interface review package 4: the input steps. Where a value comes from as one small control at
   the right of the unit; fields that pair two across on a wide screen; "More details" as one
   closed fold per sub-group; an empty list as its "Add" button only; the drawing as one tab
   stop (a band being moved is outlined); the hint under a field spaced on a phone */
.prov{display:inline-flex;align-items:center;min-height:32px;padding:.1rem .65rem;border-radius:999px;border:1px solid var(--line);
background:var(--paper);color:var(--soft);font-size:.82rem;font-weight:600;line-height:1.2;white-space:nowrap}
.prov:hover{border-color:var(--soft)}
.prov.p-estimated{color:var(--cl);background:var(--cl-bg);border-color:currentColor}
.prov.p-measured{color:var(--ok);background:var(--ok-bg);border-color:currentColor}
.provrow{margin:.35rem 0 0}
.provhelp{margin:.4rem 0 .2rem;padding:.3rem .6rem;border-left:3px solid var(--line)}
.typical{margin-top:.3rem}
.typical .provreset{font-size:inherit;padding:0 .1rem;min-height:0}
.qpair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 24px;align-items:start}
.qpair.qhead .subhead{margin-bottom:0}
.morehead{margin:1.2rem 0 .2rem}
.moregrp{margin:.45rem 0}
.moregrp>summary{min-height:40px}
svg .band.moving{stroke:var(--orange);stroke-width:4;stroke-dasharray:5 3;opacity:1}
@media (max-width:860px){
.qpair{grid-template-columns:minmax(0,1fr)}
.qpair.qhead{display:none}
.prov{min-height:40px;padding:.2rem .8rem}
.typical{margin-top:.5rem;line-height:1.45}
.typical .provreset{min-height:40px}
.front-ex{flex-direction:column;align-items:flex-start}
.front-ex .exlist{flex:none;width:100%}
.front-ex .exrow{flex-direction:column;align-items:flex-start;margin-left:0}
.front-ex .exitem::before{display:none}
.sum .btn.link{display:inline-flex;align-items:center;min-height:40px}
}
@media (min-width:861px){
.routeedit thead tr,.routeedit tbody tr{display:grid;grid-template-columns:repeat(var(--nf),minmax(0,1fr)) minmax(7rem,auto) 2.8rem;gap:.25rem;align-items:end}
.routeedit tbody tr{border-top:1px solid var(--line);padding:.35rem 0 .15rem;align-items:center}
.routeedit th:first-child{display:none}
.routeedit td.lname{grid-column:1/-1;min-width:0}
.routeedit td.lname input{width:100%;min-width:0;font-weight:700}
.routeedit th,.routeedit td{padding:0}
.routeedit td.lact{grid-column:auto}
}
svg .colkey{fill:var(--ink)}
/* B4: "How far each setting can go", one block per row, the bar across the block */
.wsets{grid-template-columns:minmax(0,1fr)}
.wfig,.wbar2,.wscale{max-width:none}
.wbar2{width:100%;height:26px}
/* the input steps: a pair of fields two across sits on one line with one rule above it; under
   the column heads ("Unwind reel", "Rewind reel") a label does not repeat its head */
.qpair{border-top:1px solid var(--line)}
.qpair>.q{border-top:0}
.qpair.qhead,.qhead+.qpair{border-top:0}
@media (min-width:861px){
.qpair .qpre{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.qpair .qrest{display:inline-block}.qpair .qrest::first-letter{text-transform:uppercase}
}
@media (max-width:860px){.qpair{border-top:0}.qpair>.q{border-top:1px solid var(--line)}}
/* B6: one fold style for groups (a bordered box, its title bold) and one for row details (a
   blue line); the triangle is always in front of the words */
summary{list-style:none;cursor:pointer}
summary::-webkit-details-marker{display:none}
summary::before{content:'\25B8';display:inline-block;width:1.1em;flex:none;color:var(--soft);font-weight:400;text-decoration:none}
details[open]>summary::before{content:'\25BE'}
details.more,details.addons{border:1px solid var(--line);border-radius:8px;background:var(--card);padding:.2rem .8rem;margin:.8rem 0}
details.more>summary,details.addons>summary{font-weight:700;padding:.5rem 0;min-height:40px}
details.addons details.more{background:var(--paper)}
.rdet>summary,.cs>summary,.apart>summary,.actd>summary,details.inline>summary,.cmore>summary,.marks>summary,.rtl>summary,
details.small>summary,.profile details>summary,.stripcard details:not(.more)>summary,.trust details>summary,.lofold>summary,.fric details>summary{color:var(--blue-text);font-weight:600;font-size:.9rem;text-decoration:none}
.rdet>summary::before,.cs>summary::before,.apart>summary::before,.actd>summary::before,details.inline>summary::before,.cmore>summary::before,
.marks>summary::before,.rtl>summary::before,details.small>summary::before,.profile details>summary::before,.trust details>summary::before,.lofold>summary::before{color:var(--blue-text)}
.acdet>summary::before{content:none}
.acdet>summary .acs1 b::after{content:none}
.acdet>summary .acs1 b::before{content:'\25B8';display:inline-block;width:1.1em;color:var(--blue-text);font-weight:400}
.acdet[open]>summary .acs1 b::before{content:'\25BE'}
/* B2: a row's "details" on a phone is a 44 px target across the row */
@media (max-width:860px){.srow .rdet>summary,.fric .rdet>summary{display:flex;align-items:center;min-height:44px;width:100%}}
/* A6: on a wide screen the trust level sits under the headline across the card: the meter at
   the left, "Why not higher?" beside it in two columns, so no tall empty area is left */
@media screen and (min-width:861px){
.headline{grid-template-columns:minmax(0,1fr)}
.trustwrap.trust-top .trust{display:grid;grid-template-columns:250px minmax(0,1fr);grid-template-rows:auto auto 1fr;gap:.2rem 28px;align-items:start}
.trustwrap.trust-top .trust>strong,.trustwrap.trust-top .trust>.meter,.trustwrap.trust-top .trust>p{grid-column:1}
.trustwrap.trust-top .trust>details{grid-column:2;grid-row:1/span 3;margin:0}
.trustwrap.trust-top .trust>details>ul{columns:2;column-gap:28px;margin:.2rem 0}
.trustwrap.trust-top .trust>details>ul>li{break-inside:avoid}
}
/* A7: why a partial answer counts as a match */
.evsub .why{font-weight:600}
/* E5: blue words on a tinted background (the badge "computed, no limit", the word "fits" on an
   opened shortlist bar) at 4.5 : 1 or more in the light theme */
:root{--blue-text:#245A86}
@media (prefers-color-scheme:dark){:root{--blue-text:var(--blue)}}
.k-computed,.stand.s-fits{color:var(--blue-text)}
/* SPEC27 package 7: "Propose passes for me" (the choice above the route, its gauges and the
   fold "How the tool chooses"), the card "The proposed passes" and the fold "The recipe, state
   by state" of "Along the coil": a matrix on a wide screen, one block per state on a phone (no
   table scrolls sideways); a cell with no model is grey */
.recipe-choice .chips{flex-wrap:wrap}
/* the last pass: one sheet or a double pass */
.lastpass{display:flex;gap:.9rem;align-items:center;border-left:4px solid var(--line);padding:.3rem 0 .3rem .8rem;margin:.5rem 0 1rem}
.lastpass.thin{border-left-color:var(--blue)}.lastpass.refused{border-left-color:var(--red)}
.lastpass p{margin:.15rem 0}.lpsvg{flex:none;width:92px;height:auto}
.lp-roll{fill:var(--panel);stroke:var(--soft);stroke-width:1.5}.lp-a,.lp-b{fill:none;stroke-width:3}
.lp-a{stroke:var(--ink)}.lp-b{stroke:var(--blue)}
.recipe-in{border-left:4px solid var(--blue);padding:.1rem 0 .1rem .8rem;margin:.2rem 0 1rem}
.badge.fromprod{color:var(--blue-text);border:1px solid currentColor;border-radius:999px;padding:0 .45rem;font-size:.8rem;font-weight:600}
.k-no_model{color:var(--na);background:var(--panel);border-style:dashed}
.recipe .rcsent{font-weight:600;margin:.5rem 0}
.rcbinds{margin:.2rem 0 .6rem;padding-left:1.2rem}.rcbinds li{margin:.15rem 0}
.rcdet{margin:.2rem 0}
.rcstates>summary{font-weight:600}
.rcmat{max-width:100%}
.rctab{border-collapse:collapse;width:100%;table-layout:fixed;font-size:.78rem;margin:.4rem 0}
.rctab th,.rctab td{border:1px solid var(--line);padding:.2rem .25rem;vertical-align:top;text-align:left;overflow-wrap:anywhere}
.rctab thead th{font-size:.72rem;color:var(--soft);font-weight:600;line-height:1.15}
.rctab thead th:first-child,.rctab tbody th{width:9.5rem}
.rctab tbody th{font-weight:600;font-size:.78rem}
.rcnote{display:block;font-weight:400;color:var(--soft);font-size:.7rem}
.rctab .rc-na{color:var(--soft);text-align:center}
.rctab .rc-no_model,.rcitem.rc-no_model{background:var(--panel);color:var(--na)}
.rctab .rc-not_assessed .rcv{color:var(--na)}
.rcv{display:inline}.rcv.mark{cursor:help;border-bottom:1px dotted var(--soft)}
.rcend{color:var(--soft)}.rcmore{color:var(--blue-text);font-weight:600}
.rcpl{display:block;margin-top:.15rem}.rcpl .st{font-size:.72rem;padding:0 .3rem;white-space:normal}
.rcblocks{display:none}
.rcblock{border:1px solid var(--line);border-radius:8px;padding:.3rem .6rem;margin:.5rem 0;background:var(--card)}
.rcblock h4{margin:.2rem 0 .3rem;font-size:.92rem}
.rcblock dl{margin:0}.rcitem{border-top:1px solid var(--line);padding:.3rem .2rem}
.rcitem dt{font-size:.78rem;color:var(--soft);font-weight:600}.rcitem dd{margin:0;font-size:.9rem;overflow-wrap:anywhere}
.rcl{display:block}
.rcall li{margin:.2rem 0;overflow-wrap:anywhere}
@media (max-width:860px){.rcmat{display:none}.rcblocks{display:block}}
/* SPEC28 package 4: the connection bar, the line of the waiting view, deleting a run */
.connbar{position:sticky;top:0;z-index:25;background:var(--cl-bg);color:var(--ink);border-bottom:2px solid var(--amber);padding:.5rem 16px}
.connbar[hidden]{display:none}
.connbar p{margin:0 auto;max-width:1180px;display:flex;flex-wrap:wrap;align-items:center;gap:.2rem .9rem}
.connbar .small{color:var(--soft)}
.connline{margin:.2rem 0 .7rem;padding:.4rem .7rem;border-left:5px solid var(--amber);background:var(--cl-bg)}
.connline strong{font-weight:700}
.connline[hidden]{display:none}
.connline .small{font-weight:400;color:var(--soft)}
.prevbtn .runmark.off{color:var(--cl);background:var(--cl-bg)}
.drawer .runrow{display:flex;align-items:flex-start;gap:.4rem}
.drawer .runrow .runitem{flex:1 1 auto;min-width:0}
.btn.rundel{flex:none;min-height:36px;padding:.3rem .6rem;font-size:.9rem;color:var(--red)}
.btn.danger{background:var(--red);border-color:var(--red);color:var(--card);font-weight:700}
.delask{margin:.4rem 0 .2rem;padding:.6rem .8rem;border:1px solid var(--line);border-top:4px solid var(--red);border-radius:8px;background:var(--card)}
.delask p{margin:0 0 .6rem;font-weight:600}
.delask p.err{color:var(--red);font-weight:400}
.delask .askbtns{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:.6rem}
#delslot .delask{max-width:560px;margin-top:.8rem}
.deldone{margin:.2rem 0 .6rem;padding:.4rem .7rem;border-left:5px solid var(--ok);background:var(--ok-bg)}
.deldone:focus{outline:none}.deldone:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.runsbad{margin:.6rem 0;padding:.6rem .8rem;border:1px solid var(--red);border-radius:8px}
.runsbad p{margin:0 0 .5rem}
.runcount{margin:.2rem 0 .4rem}
@media (max-width:860px){.connbar{padding:.45rem 12px}
.connbar .btn.primary,.delask .btn,.banner .takeaway .btn.primary{min-height:44px}
.btn.rundel{min-height:40px}}
@media print{.connbar,.connline{display:none!important}}
/* SPEC28 package 5: the skip link, the error bar, a part that could not be drawn, "Previous
   runs" as a modal dialog, and tap targets of at least 32 px on a phone or a touch screen */
.skip{position:absolute;left:8px;top:-80px;z-index:60;background:var(--card);color:var(--blue);padding:.6rem 1rem;
border:2px solid var(--focus);border-radius:6px;font-weight:700;text-decoration:underline}
.skip:focus{top:8px}
/* on a wide screen the link sits in the empty middle of the top bar, over no text */
@media (min-width:1000px){.skip{left:50%;transform:translateX(-50%)}}
#app:focus{outline:none}
.errbar{position:sticky;top:0;z-index:26;background:var(--card);color:var(--ink);border-bottom:3px solid var(--red);border-top:3px solid var(--red);padding:.5rem 16px}
.errbar p{margin:0 auto;max-width:1180px;display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .9rem}
body.has-errbar .resbar{top:var(--errbar-h,0)}
.partfail{border-left:5px solid var(--amber)}
.partfail p{margin:0}
.addon-section>summary .s-fail{grid-column:2;display:block;font-size:.875rem;font-weight:600;color:var(--orange-text)}
dialog.drawer{position:fixed;inset:0 0 0 auto;margin:0;height:100%;max-height:none;max-width:none;width:min(440px,100%);
color:var(--ink);border:0;border-left:2px solid var(--ink)}
dialog.drawer::backdrop{background:rgba(0,0,0,.35)}
@media (max-width:600px){dialog.drawer{width:100%;border-left:0;box-shadow:none}}
@media print{.errbar,.skip{display:none!important}}
@media (max-width:600px),(pointer:coarse){
button,.btn,.btn.link,[role=tab],.rb-chip{min-height:32px;min-width:32px}
.btn.link{display:inline-flex;align-items:center;justify-content:center}
.btn.primary{min-height:44px}
details>summary{min-height:32px;padding-top:5px;padding-bottom:5px}
.srow .s2.mark{display:flex;align-items:center;min-height:32px}
.rcv.mark{display:inline-block;padding:5px 0}
.term.mark,.flabt.mark{padding:8px 8px;margin:0 -8px}
details.inline>summary{padding-top:8px;padding-bottom:8px}
.addon-index a,.endsref a{padding:8px 0}
.takeaway,.askbtns,.pbtns{gap:.6rem}
}
/* SPEC28 package 7: the installed program. "Quit the app" is a quiet button at the end of the
   top bar; the version is a small line at the foot of every screen; the two folder buttons of
   "Previous runs" are small; the stopped page is one calm card */
.topbar .quitbtn{background:none;border-color:transparent;color:var(--soft)}
.topbar .quitbtn:hover{border-color:var(--line);color:var(--ink)}
.appfoot{max-width:1180px;margin:0 auto;padding:4px 16px 18px;color:var(--soft);font-size:.78rem;text-align:center}
.drawer .folders{display:flex;flex-wrap:wrap;gap:.4rem;margin:.1rem 0 .7rem}
.btn.small{min-height:34px;padding:.2rem .6rem;font-size:.85rem}
.stopped{max-width:640px;margin:2rem auto 0;border:1px solid var(--line);border-radius:8px;padding:16px;background:var(--card)}
.stopped h2{margin-top:0}
@media print{.appfoot{padding:0}}
/* SPEC28 package 7b: a data sheet for the shopfloor (two quiet links, two dialogs, one note) */
.sheetline{display:flex;flex-wrap:wrap;align-items:center;gap:0 .5rem;margin:-.2rem 0 .8rem}
.sheetline .sl-links{display:inline-flex;flex-wrap:wrap;align-items:center;gap:0 .4rem}
.sheetline .btn.link{min-height:36px;padding:.2rem .1rem}
.sheetline .sl-dot{color:var(--soft)}
dialog.ask.sheetdlg{max-width:min(560px,calc(100% - 24px));max-height:calc(100vh - 32px);overflow:auto;border-top-color:var(--blue)}
dialog.sheetdlg h2{font-size:1.1rem;margin:0 0 .5rem}
dialog.sheetdlg p{font-weight:400;margin:0 0 .6rem}
dialog.sheetdlg p.sd-counts,dialog.sheetdlg p.sd-replace{font-weight:600}
dialog.sheetdlg .sd-warn{border-left:4px solid var(--amber);padding:.3rem .6rem;background:var(--panel);border-radius:4px}
dialog.sheetdlg fieldset{border:1px solid var(--line);border-radius:6px;margin:0 0 .7rem;padding:.4rem .7rem .5rem}
dialog.sheetdlg legend{font-weight:700;padding:0 .3rem}
dialog.sheetdlg legend .btn.link{font-weight:400;margin-left:.5rem;min-height:32px}
dialog.sheetdlg fieldset ul{list-style:none;margin:0;padding:0;columns:2 15rem;column-gap:1rem}
dialog.sheetdlg fieldset li{break-inside:avoid}
dialog.sheetdlg .chk{display:flex;align-items:flex-start;gap:.45rem;min-height:34px;padding:.2rem 0;cursor:pointer}
dialog.sheetdlg .chk input{margin-top:.25rem;flex:none;width:1.05rem;height:1.05rem}
dialog.sheetdlg .sg-forms .chk{flex-wrap:wrap}
dialog.sheetdlg .sg-forms .chk .small{flex-basis:100%;margin-left:1.5rem;margin-top:-.2rem}
dialog.sheetdlg .err:empty{display:none}
.sd-list{margin:0 0 .6rem;border:1px solid var(--line);border-radius:6px;padding:.2rem .6rem}
.sd-list>summary{cursor:pointer;font-weight:700;min-height:36px;padding:.4rem 0}
.sd-list ul{margin:.1rem 0 .4rem;padding-left:1.1rem}
.sd-list li{margin:.25rem 0}
.sd-list .sv{font-variant-numeric:tabular-nums;background:var(--panel);border-radius:3px;padding:0 .3rem}
.sd-look{border-left:4px solid var(--amber)}
.sd-list .sst{font-weight:600}
.sd-list .badge{font-weight:600}.sd-list .badge.sm-measured{color:var(--green)}.sd-list .badge.sm-estimated{color:var(--amber)}
.sheetnote{border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:6px;padding:.5rem .8rem;margin:0 0 1rem;background:var(--panel)}
.sheetnote p{margin:0 0 .3rem}.sheetnote ul{margin:.2rem 0 .3rem;padding-left:1.1rem}
.sheetnote li{margin:.2rem 0}.sheetnote .sq{font-weight:600}.sheetnote .btn.link{min-height:32px}
@media (max-width:600px){.sheetline .btn.link{min-height:40px}dialog.ask.sheetdlg{padding:.8rem .8rem}
dialog.sheetdlg .askbtns .btn{flex:1 1 auto;min-height:44px}.sheetnote .btn.link{min-height:40px}}
@media print{.sheetnote{display:none}}
/* SPEC28 package 9: interactive tables. The controls are quiet: one small fold "Table tools"
   above a table, closed by default; a line says what a control changed while one is in force.
   Chips are buttons with a word (aria-pressed), never an icon alone */
.ttools{margin:.2rem 0 .4rem;font-size:.86rem}
.ttools>summary{cursor:pointer;color:var(--soft);font-weight:600;min-height:32px;padding:.3rem 0;width:max-content}
.ttools>summary:hover{color:var(--ink)}
.tbar{display:flex;flex-direction:column;gap:.35rem;border-left:3px solid var(--line);padding:.3rem 0 .35rem .6rem;margin:.1rem 0 .3rem}
.tgrp{display:flex;flex-wrap:wrap;align-items:center;gap:.3rem .35rem;margin:0}
.tgrp .tlab{font-size:.8rem;color:var(--soft);min-width:5.5rem;font-weight:600}
.tchip{display:inline-flex;align-items:center;gap:.3em;border:1px solid var(--line);background:var(--card);border-radius:999px;
padding:.15rem .65rem;min-height:30px;font-size:.84rem;color:var(--ink)}
.tchip:hover{border-color:var(--soft)}
.tchip.on,.tchip[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.tchip .n{font-variant-numeric:tabular-nums;color:inherit;opacity:.75;font-size:.78rem}
.tchip .mk{width:11px;height:11px}
.tchip.on .mk .k{stroke:var(--ink)}
.tbtn{min-height:30px;padding:.1rem .6rem;font-size:.84rem}
[data-done]::after{content:' — ' attr(data-done);color:var(--green);font-weight:600}
.tcheck{display:inline-flex;align-items:center;gap:.3rem;font-size:.84rem;min-height:30px;padding:0 .4rem 0 0;cursor:pointer}
.tsearch input{flex:1 1 12rem;min-width:0;max-width:22rem;min-height:34px;border:1px solid var(--line);border-radius:6px;padding:.25rem .5rem;background:var(--card)}
.tnote{margin:0}
.tactive{font-size:.84rem;color:var(--soft);margin:.1rem 0 .4rem}
.tactive .btn.link{font-size:.84rem}
.thsort{white-space:nowrap}
.thsort,.thpin{border:0;background:none;padding:0;font:inherit;color:inherit;text-align:left;cursor:pointer;font-weight:inherit}
.thsort:hover,.thpin:hover{text-decoration:underline}
.thsort .sarr{color:var(--soft);font-size:.8em}
th[aria-sort=ascending] .sarr,th[aria-sort=descending] .sarr{color:var(--ink)}
.copybox{border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:6px;padding:.4rem .6rem;margin:.2rem 0 .6rem;background:var(--panel)}
.copybox p{margin:.1rem 0 .3rem}.copybox textarea{width:100%;font:12px/1.35 ui-monospace,Menlo,Consolas,monospace;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:4px}
.tag.pin{background:var(--ink);color:var(--paper);border-color:var(--ink);font-weight:600}
.pinline{font-size:.88rem;margin:.1rem 0 .4rem}
/* T1: the view choice at the top of the card; "Both" stacks the whole route over the pass tabs
   (a phone: two tabs); the whole route is a table, checks as rows and passes as columns */
.vswitch{display:flex;flex-wrap:wrap;align-items:center;gap:.3rem .6rem;margin:.1rem 0 .5rem}
.vswitch .vlab{font-size:.86rem;color:var(--soft);font-weight:600}
.vseg{flex-wrap:wrap;font-size:.9rem}
.vseg label{padding:.25rem .7rem;min-height:34px}
.vhead{margin:1rem 0 .3rem;font-size:1rem;padding-top:.6rem;border-top:1px solid var(--line)}
.vhead:first-of-type{border-top:0;padding-top:0;margin-top:.4rem}
.rmatw{max-width:100%;overflow-x:auto;margin:.2rem 0 .6rem}
.rmat{border-collapse:separate;border-spacing:0;width:100%;font-size:.86rem}
.rmat th,.rmat td{border-bottom:1px solid var(--line);padding:.25rem .4rem;text-align:left;vertical-align:middle}
.rmat .c0{position:sticky;left:0;background:var(--card);z-index:1;min-width:11rem;max-width:18rem;font-weight:600}
.rmat thead th{vertical-align:bottom;border-bottom:2px solid var(--ink)}
.rmat thead .c0{font-size:.8rem;color:var(--soft)}
.rmat tbody th.c0{font-weight:600}
.rmat tr.gh th{font-size:.76rem;text-transform:uppercase;letter-spacing:.04em;color:var(--soft);padding-top:.7rem;font-weight:700;background:var(--card)}
.phead{display:flex;flex-direction:column;align-items:flex-start;gap:.1rem;border:1px solid var(--line);border-radius:8px;background:var(--card);padding:.25rem .45rem;min-width:5.5rem;width:100%;text-align:left}
.phead:hover{border-color:var(--soft)}
.phead .pt{font-weight:700}.phead .pg{font-size:.76rem;color:var(--soft);font-weight:400;line-height:1.2}
.phead .pc{display:flex;flex-wrap:wrap;gap:2px}.phead .cnt{font-size:.68rem;margin:0;padding:0 .2rem}
.rmat th.pinned .phead{border:2px solid var(--ink);background:var(--panel)}
.rmat td.pinned,.rmat th.pinned{background:var(--panel)}
.rcell{display:flex;align-items:center;gap:.3rem;min-height:26px;outline-offset:1px}
.rcell .mbar2{width:100%;max-width:130px;height:16px}
.cmk{display:inline-flex;flex:none;background:none!important;border:0}
.cmk .mk{width:13px;height:13px}
.cmk.none{color:var(--soft);width:13px;justify-content:center}
.rcell .nw,.cmark .nw{font-size:.74rem;color:var(--soft);white-space:nowrap}
.rmat .nw[aria-hidden]{color:var(--soft)}
.ptab.pinned{box-shadow:inset 0 -3px 0 var(--ink)}
.vtabs{display:flex;gap:4px;margin:.2rem 0 .6rem;border-bottom:2px solid var(--ink)}
.vtab{flex:1 1 0;border:1px solid var(--line);border-bottom:0;border-radius:8px 8px 0 0;background:var(--card);padding:.4rem .5rem;min-height:44px;font-weight:600;color:var(--soft)}
.vtab.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.cblocks{list-style:none;padding:0;margin:.2rem 0}
.cblock{border-top:1px solid var(--line);padding:.4rem 0}
.cblock .cbn{margin:0 0 .25rem;font-weight:600;font-size:.92rem}
.cmarks{display:flex;flex-wrap:wrap;gap:4px}
.cmark{display:inline-flex;align-items:center;gap:.25rem;border:1px solid var(--line);border-radius:6px;background:var(--card);padding:.15rem .4rem;min-height:34px;min-width:44px;font-size:.8rem}
.cmark[aria-expanded=true]{border:2px solid var(--ink)}
.cmark.pinned{background:var(--panel);box-shadow:inset 0 -3px 0 var(--ink)}
.cdet{margin:.3rem 0 0;padding:.2rem .5rem;background:var(--paper);border-radius:6px}
.routepass{margin:.4rem 0}
/* issue 95: the strip break indicators, in plain ink (never the colours of the limit marks) */
.lvl{flex:none;vertical-align:-1px}.lvl .on{fill:var(--ink)}.lvl .off{fill:none;stroke:var(--strip-edge);stroke-width:.8}
.rmat tr.bh th{border-top:2px solid var(--ink);padding-top:.6rem}
.bcell{display:inline-flex;align-items:center;gap:.35rem;min-height:26px;font-size:.82rem;outline-offset:1px}
.bblocks{list-style:none;padding:0;margin:.2rem 0}.bblocks li{border-top:1px solid var(--line);padding:.4rem 0}
.bblocks .cbn{margin:0 0 .25rem;font-weight:600;font-size:.92rem}
.bcells{display:flex;flex-wrap:wrap;gap:.2rem .9rem}.bcells .bcell{min-height:34px}
.bbands{display:flex;flex-wrap:wrap;gap:.1rem 1rem}.bfoot p{margin:.25rem 0}.bfoot ul{margin:.2rem 0;padding-left:1.1rem}
.breaks{border-top:2px solid var(--ink);margin-top:.9rem}
.blist{list-style:none;padding:0;margin:.3rem 0}.blist li{display:flex;gap:.6rem;border-top:1px solid var(--line);padding:.35rem 0}
.blist p{margin:0}.blist .bmk{flex:none;width:20px}.blist li>div{min-width:0}
/* issue 95: output, drive energy and the off-gauge length: plain tables of figures */
.figs{border-top:2px solid var(--ink);margin-top:.9rem}.figs p{margin:.25rem 0}
.figs ul{margin:.3rem 0;padding-left:1.1rem}.figs .fkey{font-size:.93rem}
.figtab{max-width:72rem}.figtab .fg{text-align:right;font-variant-numeric:tabular-nums}
.figtab tbody th{color:inherit;font-size:inherit}
.figtab tr.rt th,.figtab tr.rt td{font-weight:700;border-top:2px solid var(--line)}
@media (max-width:860px){.figtab tbody th{display:block;border:0;padding:.1rem 0}
.figtab td.fg{display:flex;justify-content:space-between;gap:.8rem;text-align:right}
.figtab tr.rt th,.figtab tr.rt td{border-top:0}}
/* T3: a pinned state; T4: a fixed header; T8: search, filters and two runs to compare */
.rctab th.rc-pin,.rctab td.rc-pin{background:var(--panel);box-shadow:inset 2px 0 0 var(--ink),inset -2px 0 0 var(--ink)}
.rcblock.rc-pin{border:2px solid var(--ink)}
.rctab thead .thpin{font-size:.72rem;color:var(--soft);font-weight:600;line-height:1.15;text-decoration:underline dotted}
@media (min-width:861px){.result .actab thead th,.result .rctab thead th{position:sticky;top:54px;z-index:2;background:var(--card)}}
.runrow.picking{grid-template-columns:auto minmax(0,1fr) auto}
.runrow .rpick{display:flex;align-items:center;justify-content:center;min-width:36px;min-height:36px;cursor:pointer}
.runrow .rpick input{width:1.15rem;height:1.15rem;margin:0}
.cmpbar{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem .6rem;font-size:.88rem;margin:.2rem 0 .4rem}
dialog.ask.cmpdlg{max-width:min(620px,calc(100% - 24px));max-height:calc(100vh - 32px);overflow:auto;border-top-color:var(--blue)}
dialog.cmpdlg h2{font-size:1.1rem;margin:0 0 .4rem}
dialog.cmpdlg p,dialog.cmpdlg li{font-weight:400}
/* the run bar of the set-up path: "Show the set-up result" beside the quick or detailed choice */
.vpick{display:inline-flex;align-items:center;gap:.4rem;font-size:.9rem}
.vpick label{color:var(--soft);font-weight:600}
.vpick select{border:1px solid var(--line);border-radius:6px;background:var(--card);padding:.3rem .4rem;min-height:36px;max-width:16rem}
@media (max-width:860px){.vpick select{max-width:9.5rem;min-height:36px}.vpick{font-size:.86rem}
.tgrp .tlab{min-width:0;flex-basis:100%}
.vseg label{padding:.25rem .5rem}}
@media (min-width:861px){.tnarrow{display:none}}
@media (max-width:600px),(pointer:coarse){.tchip,.tbtn,.thpin,.thsort,.tcheck,.ttools>summary{min-height:32px}.thpin,.thsort{min-width:32px;display:inline-flex;align-items:center}}
@media print{.ttools,.tactive,.pinline,.vswitch,.copybox{display:none!important}}
/* SPEC28 package 10: charts on ECharts and their one interaction layer */
.ecfig{margin:.3rem 0 .8rem;min-width:0;max-width:1000px}
.ecchart{width:100%;position:relative;border-radius:6px;outline-offset:3px}
.ecchart:focus-visible{outline:3px solid var(--focus)}
.ecbar{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem 1rem;margin:.1rem 0 .2rem}
.ecsers,.eczoom{display:flex;flex-wrap:wrap;gap:.3rem;align-items:center}
.ecser,.ecz{display:inline-flex;align-items:center;gap:.35em;border:1px solid var(--line);background:var(--card);border-radius:999px;
padding:.1rem .6rem;min-height:32px;font-size:.82rem;color:var(--ink);text-align:left;line-height:1.2}
.ecser:hover,.ecz:hover{border-color:var(--soft)}
.ecser.off{color:var(--soft);border-style:dashed;background:transparent}
.ecser.off svg{opacity:.35}
.ecz.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.eckey{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:.2rem 1rem;font-size:.82rem;color:var(--soft)}
.eckey li,.ecser{max-width:100%}
.eckey svg,.ecser svg{flex:none;vertical-align:middle;margin-right:.2rem}
.ecpin{margin:0;font-size:.84rem}.ecpin:empty{display:none}
.ecread{margin:.2rem 0 .3rem;padding:.3rem .6rem;border-left:3px solid var(--focus);background:var(--panel);font-size:.875rem;border-radius:0 4px 4px 0}
.ecread:empty{display:none}
.ectools{margin:.1rem 0 .2rem;font-size:.84rem}.ectools>summary{cursor:pointer;color:var(--soft);min-height:32px;display:flex;align-items:center}
.ecsaves{display:flex;flex-wrap:wrap;gap:.4rem;padding:.2rem 0}.ecsaves .btn{min-height:34px;font-size:.84rem;padding:.2rem .7rem}
.ecreadings{margin:.2rem 0 .4rem;padding-left:1.1rem}
.ecmissing{border-left:4px solid var(--amber);background:var(--panel);padding:.45rem .8rem;margin:0 0 12px;font-weight:600}
.ecfail{margin:.2rem 0}
.ecnone .eclist>summary{font-weight:600}
.fig.ecwide{max-width:none}
tr.ecmark td{background:var(--panel);box-shadow:inset 0 0 0 9999px rgba(127,127,127,.08)}
tr.pinned td{background:var(--panel)}tr.pinned td:first-child{box-shadow:inset 3px 0 0 var(--ink)}
@media (max-width:600px),(pointer:coarse){.ecser,.ecz{min-height:34px}}
@media print{.ecbar,.ecread,.ectools,.ecpin,.ecmissing{display:none!important}
.ecchart{height:auto!important;break-inside:avoid}.ecchart>div{width:100%!important;height:auto!important}
.ecchart svg{position:static!important;width:100%!important;height:auto!important;max-width:100%}
.ecchart>div+div{display:none!important}.ecfig{max-width:100%}}
.ecbar svg,.ecfig .eckey svg{width:26px!important;height:10px!important;max-width:none!important;display:inline-block}
.fig .ecchart svg{width:auto;height:auto}.ecfig .eknotes svg[viewBox="0 0 14 14"]{width:14px!important;height:14px!important}
.eknotes{margin:.1rem 0 .3rem}.ezhint{margin:.1rem 0 0;flex-basis:100%}
@media print{.ecprint{display:block!important}.ecprint .ecchart{height:auto!important}}
.ecfig.ecw{max-width:none}
svg line.ecwline{stroke:var(--ink);stroke-width:1.5;stroke-dasharray:4 3;pointer-events:none}
@media print{.smprint .ecchart,.lpprint .ecchart{height:auto!important}.smprint .eckey svg,.lpprint .eckey svg,.p3print .eckey svg{width:26px!important;height:10px!important;max-width:none!important}}
/* SPEC29 package 18: thin gauges and the doubled pass (06h_thin.js) */
.thin{border-left:4px solid var(--amber);padding:.15rem .7rem;margin:.35rem 0 .2rem}
.thin .tl1{font-weight:600;margin:.15rem 0}.thin .tl2{font-size:.88rem;margin:.15rem 0}
.thin details.tpair>summary,.drules>summary,.sbands>summary{color:var(--blue-text);font-weight:600;font-size:.9rem}
.tpair{margin:.3rem 0}.tpair .tconc{font-weight:600;margin:.35rem 0}
.tpairtab tr.tcase td{font-weight:600}
.noise{border-left:4px solid var(--line);padding:.1rem .7rem;margin:.3rem 0;color:var(--soft)}
.doubled .dgauges{margin:.2rem 0 .4rem}.doubled .tl1{font-weight:600}
.drl,.sbl{list-style:none;padding:0;margin:.3rem 0}.drl li,.sbl li{margin:.35rem 0}
.drl .cond,.sbl .cond{display:block;font-size:.86rem;color:var(--soft);margin-left:1.2rem}
.drl .cond.needin{color:var(--ink)}
.rcdoubled{border-left:4px solid var(--amber);padding:.2rem .7rem;margin:.6rem 0}
.rcdoubled p{margin:.2rem 0}.ctxblk{border-top:1px dashed var(--line);margin-top:.4rem;padding-top:.2rem}
.floormark{margin:.3rem 0}
/* SPEC29 package 19: the rows of the spray header, one block per row on every width */
.scrollbox:has(.rowsedit){overflow-x:visible}
.rowsedit thead{display:none}
.rowsedit,.rowsedit tbody{display:block;width:100%}
.rowsedit tr{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.35rem .7rem;
border:1px solid var(--line);border-radius:8px;padding:.5rem .6rem;margin:.5rem 0;background:var(--card)}
.rowsedit td{display:block;padding:0;min-width:0}
.rowsedit td[data-label]::before{content:attr(data-label);display:block;font-size:.76rem;color:var(--soft);line-height:1.2;margin-bottom:.1rem}
.rowsedit .flab{display:block;font-size:.76rem;color:var(--soft);line-height:1.2;margin-bottom:.1rem}
.rowsedit .flabt{border-bottom:0}
.rowsedit td.ldel{grid-column:-2/-1;justify-self:end;align-self:end}
.rowsedit .rmw{display:inline}
.rowsedit input,.rowsedit select{min-width:0}
.typlink{margin:.3rem 0 .6rem}
@media (max-width:600px){.rowsedit tr{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.srow .thin,.srow .noise{grid-column:1/-1}
.thin .tl1{font-weight:600}
/* SPEC30 package 11: between the passes, the coil weight's packing share, the rolls the strip turns */
.wwait{cursor:help;border:1px dashed var(--soft);margin:0 .35rem}
.wwait:focus{outline:2px solid var(--ink);outline-offset:2px}
.packshare{margin:4px 0 0;color:var(--ink)}
.nowall{font-size:13px}
.waitsedit{max-width:420px}
.waitsedit .wpass{font-weight:600}
/* the waits stay a two-column table on a phone (the pass, its wait): one short row each */
@media (max-width:600px){
.listedit.waitsedit{display:table;width:100%}
.listedit.waitsedit thead{display:table-header-group}
.listedit.waitsedit tbody{display:table-row-group}
.listedit.waitsedit tr{display:table-row;border:0;padding:0;margin:0;background:none}
.listedit.waitsedit td{display:table-cell;padding:.2rem;vertical-align:middle}
.listedit.waitsedit td[data-label]::before{content:none}
.listedit.waitsedit td.wpass{width:4rem}
}
/* issue 95: what changed before it started */
.histrows{list-style:none;margin:.4rem 0 0;padding:0}
.histrows li{border-top:1px solid var(--line);padding:.55rem 0}
.histrows li:first-child{border-top:0}
.histrows p{margin:.15rem 0}
.histrows .hlab{font-weight:600}
.histrows .hsrc{overflow-wrap:anywhere}
.ticks + .tickhint{margin:.3rem 0 0}
/* issue 95 (ranks 2, 6 and 8): the kinds of fault that are not bands */
.kindq{margin-top:.2rem}
.kindq + h3{margin-top:.9rem}
.kindq .chips{display:block}
.kindq .kindgroup + .kindgroup{margin-top:.45rem}
.kindq .kindhead{margin:0 0 .15rem;font-size:.82rem;color:var(--soft)}
.kindq .kindrow{display:flex;flex-wrap:wrap;gap:.3rem}
@media (min-width:900px) and (max-width:1699px){.kindq .kindrow{display:grid;grid-template-columns:repeat(2,max-content);justify-items:start}}
.kindq .chip{padding:.25rem .5rem;font-size:.88rem}
.kindq .chip:has(input:checked){font-weight:400}   /* same width when chosen: no row jumps */
.faultrows .fstand{margin-left:.35rem;font-weight:600;border:1px solid currentColor}
.faultrows .fstand.k-within{color:var(--ok);background:var(--ok-bg)}
.faultrows .fstand.k-close{color:var(--cl);background:var(--cl-bg)}
.faultrows .fstand.k-outside{color:var(--out);background:var(--out-bg)}
.fchecks{margin:.3rem 0 0;padding-left:1.4rem}
.fchecks li{margin:.2rem 0}
/* issue 96: the laptop view for variable resolution. Up to 1366 px wide nothing changes. Wider,
   the content column grows with the window (1180 px at 1366, about 1600 at 1920, at most 1880);
   the top bar and the run bar line up with it (on the front screen and the input steps the column
   stops at 1400 and 1600 px); tables, charts and the shortlist bars take the room (the bars and
   drawings up to a calm width), running text keeps a readable line length; from 1600 px "Take it with you" sits beside
   "How far to trust this"; from 2200 px the type is one step larger. Screen only: print as before */
@media screen and (min-width:1367px){
:root{--col:clamp(1180px,calc(1180px + (100vw - 1366px) * .75),1880px);--measure:42em}
:root:has(#app .inputgrid){--col:clamp(1180px,calc(1180px + (100vw - 1366px) * .75),1600px)}
:root:has(#app .front){--col:clamp(1180px,calc(1180px + (100vw - 1366px) * .4),1400px)}
.wrap,.front{max-width:var(--col)}
.topbar,.runbar{padding-left:max(16px,calc((100% - var(--col)) / 2 + 16px));padding-right:max(16px,calc((100% - var(--col)) / 2 + 16px))}
.connbar p,.errbar p{max-width:calc(var(--col) - 32px)}
.appfoot{max-width:var(--col)}
/* running text: a readable line, never the whole column */
.wrap :is(p,ul:not([class]),ol:not([class]),dl):not(.banner,.wayline,.front-ex,.printonly,.legend2,.sheetline,.connline,.resbar *,.addon-index *,.trust details>ul),
.acdet>summary .act,.evid,.flags,.howbox{max-width:var(--measure)}
.wrap :is(.card,details,section)>:is(p,ul,ol).small:not(.trust details>ul){max-width:var(--measure)}
/* the input steps: a wider side panel; the drawing at most as wide as it is drawn */
.inputgrid{grid-template-columns:minmax(0,1fr) clamp(300px,calc(300px + (100vw - 1366px) * .12),380px)}
.wrap :is(.drawing,.fig)>svg[viewBox]{max-width:1112px}
.checklist{max-width:62rem}
.picks{max-width:56rem}
/* the shortlist: a wider name column; the charts take the room */
.bar,.axis{grid-template-columns:58px minmax(0,18rem) minmax(0,1fr) 3rem}
.bars,.axis{max-width:84rem}
.ecfig{max-width:none}
}
@media screen and (min-width:1600px){
.wrap.result{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);column-gap:16px;align-items:start}
.wrap.result>*{grid-column:1/-1}
.wrap.result>details.more{margin:0 0 16px}
.wrap.result>#trust:has(+section.card.noprint){grid-column:1}
.wrap.result>#trust+section.card.noprint{grid-column:2}
}
@media screen and (min-width:2200px){html{font-size:17px}body{font-size:17px}}
/* issue 97: the 3D view. The toggle in the top bar (a switch, not a button; laptop widths only);
   the model at the top of step 3 and in the card "On the mill" of a cause result, beside the
   questions and the shortlist from 1600 px. With the toggle off none of these is drawn. The
   colours of the parts (band_plain.MILL_PART_KINDS): one token each, light and dark */
:root{--m3-bg:#DCE4E6;--m3-floor:#C8D2D4;--m3-edge:#33424D;--m3-core:#6B7780;--m3-strip:#F4F7F8;--m3-work:#93AABA;
--m3-backup:#465A69;--m3-guide:#6F8E9C;--m3-frame:#7F9A8A;--m3-spray:#2F6FA3;--m3-measure:#8E4A86;--m3-drive:#8F7C5C;--m3-band:#14202B;--m3-none:#A9B4BA;
--m3-mid:#F4F1EC;--m3-loose:#8A1F6B;--m3-tight:#1F5E9C;--m3-v-force:#8A1F6B;--m3-v-tension:#1F5E9C;--m3-v-speed:#0F6B6B;--m3-v-other:#33424D}
@media (prefers-color-scheme:dark){:root{--m3-bg:#1B2731;--m3-floor:#263541;--m3-edge:#0B1117;--m3-core:#6B7A85;--m3-strip:#D3DCE1;--m3-work:#8FA3B1;
--m3-backup:#4E616F;--m3-guide:#7395A6;--m3-frame:#668673;--m3-spray:#4F96D0;--m3-measure:#B878AE;--m3-drive:#8E7A58;--m3-band:#0E161D;--m3-none:#66757F;
--m3-mid:#D9D6D0;--m3-loose:#A32C80;--m3-tight:#2A6FB5;--m3-v-force:#E07BC0;--m3-v-tension:#6FB1F0;--m3-v-speed:#5CC4C0;--m3-v-other:#D3DCE1}}
.t3d{display:inline-flex;align-items:center;gap:.35rem;font-weight:600;cursor:pointer;min-height:40px}
.t3d input{width:1.05rem;height:1.05rem;margin:0;accent-color:var(--ink)}
.t3d:has(input:disabled){color:var(--soft);cursor:not-allowed}
.t3d-no{max-width:16rem;line-height:1.3}
@media (max-width:860px){.t3d,.t3d-no{display:none!important}}
.m3d{margin:.2rem 0 1rem;--m3h:clamp(230px,33vh,520px)}
.m3dcard .m3d{margin:0;--m3h:clamp(215px,30vh,520px)}
.m3dcols .m3d{--m3h:clamp(230px,30vh,480px)}
.m3d-grid{display:grid;grid-template-columns:minmax(0,1fr) clamp(230px,24%,340px);gap:10px;align-items:stretch}
.m3d-stage{position:relative;height:var(--m3h);border:1px solid var(--line);border-radius:8px;overflow:hidden;background:var(--m3-bg);container:m3dstage/size}
.m3d-view{position:absolute;inset:0}
.m3d-canvas{display:block;width:100%;height:100%;cursor:grab;touch-action:none}
.m3d-canvas:active{cursor:grabbing}
.m3d-canvas:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}
.m3d-labels{position:absolute;inset:0;pointer-events:none;overflow:hidden}
.m3d-labels>svg{position:absolute;inset:0}
.m3d-labels line{stroke:var(--ink);stroke-width:1.2}
.m3d-labels circle{fill:var(--ink)}
.m3d-labels line.on{stroke:var(--orange);stroke-width:1.6}
.m3d-labels circle.on{fill:var(--orange);stroke:var(--card)}
.m3d-lab{position:absolute;background:var(--card);color:var(--ink);border:1px solid var(--soft);
border-radius:5px;padding:.12rem .45rem;font-size:.85rem;font-weight:600;line-height:1.3;white-space:nowrap}
.m3d-lab.on{border-color:var(--orange);border-width:2px}
.m3d-lab small{display:block;font-weight:400;color:var(--soft);font-size:.8rem}
.m3d-band{position:absolute;height:20px;background:var(--m3-band);color:#fff;border-radius:4px;font-size:12px;font-weight:600;
line-height:20px;text-align:center;white-space:nowrap;font-variant-numeric:tabular-nums}
.m3d-pin{position:absolute;transform:translate(-50%,-50%);width:1.05rem;height:1.05rem;border-radius:50%;background:var(--amber);
color:var(--card);font-size:.72rem;font-weight:700;line-height:1.05rem;text-align:center}
.m3d-msg{position:absolute;left:12px;top:8px;margin:0;font-size:.9rem;color:var(--soft)}
.m3d-tools{position:absolute;right:6px;bottom:6px;display:flex;gap:4px}
.m3d-tools .btn{min-height:28px;padding:.1rem .55rem;background:var(--card);font-size:.82rem;white-space:nowrap}
.m3d-tset{display:flex;gap:4px}
@container m3dstage (min-width:700px) and (max-height:340px){.m3d-tools{flex-direction:column;bottom:auto;top:6px}.m3d-tools .btn{justify-content:center;flex:1 0 auto;padding:.1rem .5rem}}
.m3d-tools .btn[aria-pressed="true"][data-m3d-view-go]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.m3d-side{border:1px solid var(--line);border-radius:8px;padding:10px 12px;background:var(--card);overflow:auto;height:var(--m3h);font-size:.92rem;line-height:1.4}
.m3d-side .small{font-size:.86rem}
.m3d-side h3{font-size:1rem;margin:0 0 .2rem}
.m3d-side p{margin:.15rem 0 .4rem}
.m3d-go{list-style:none;margin:.2rem 0;padding:0}
.m3d-go li{margin:.15rem 0}
.m3d-go .btn.link{text-align:left}
.m3d-places{display:flex;flex-wrap:wrap;gap:.3rem;margin:.5rem 0 0}
.m3d-pl{display:inline-flex;align-items:center;gap:.3rem;border:1px solid var(--line);border-radius:999px;background:var(--card);
padding:.1rem .6rem;min-height:28px;font-size:.85rem}
.m3d-pl:hover{border-color:var(--soft)}
.m3d-pl.on{border-color:var(--orange);background:var(--panel);font-weight:700}
.m3d-mark{display:inline-block;min-width:1.05rem;height:1.05rem;border-radius:50%;background:var(--amber);color:var(--card);
font-size:.7rem;font-weight:700;line-height:1.05rem;text-align:center}
.m3d-warn{color:var(--amber)}
.m3d-honest{font-size:.82rem;color:var(--soft);margin:.35rem 0 0}
.m3d-legend{font-size:.82rem;color:var(--soft);margin:.35rem 0 0}
#app .m3d .m3d-honest,#app .m3d .m3d-legend ul,#app .m3d .m3d-side p{max-width:none}
.m3dcard .m3d-legend{margin:0 0 .5rem}
.m3d-legend>summary{cursor:pointer;font-weight:600;width:max-content}
.m3d-legend[open]{display:flex;flex-wrap:wrap;gap:0 .8rem}
.m3d-legend[open]::details-content{display:contents}
.m3d-legend ul{flex:1 1 0;min-width:0;list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:0 .7rem}
.m3d-legend li{display:inline-flex;align-items:center;gap:.3rem;white-space:nowrap}
.m3d-sw{width:.8rem;height:.8rem;border-radius:3px;border:1px solid var(--soft)}
.m3d-for{margin:0}
.q.m3d-here{box-shadow:-6px 0 0 var(--card),-10px 0 0 var(--orange)}
/* a framed group: the bar in the room inside its frame; a group of the list "add-ons" has no frame and
   its text starts at its own edge: the bar goes outside it, in the room of the fold around it. Nothing
   moves when a block is marked */
details.m3d-here{box-shadow:inset 4px 0 0 var(--orange)}
.addon-group>details.m3d-here{box-shadow:-6px 0 0 var(--card),-10px 0 0 var(--orange)}
.picks.m3d-here{box-shadow:-6px 0 0 var(--card),-10px 0 0 var(--orange)}
.picks.flash,details.flash>summary{animation:flash 1.6s ease-out}
/* steps 1 and 2: the picture above the questions, small and foldable; beside them on a wide window */
.m3dq{margin:.3rem 0 .6rem}
.m3dcols .m3dq{--m3h:clamp(176px,21vh,300px)}
.m3dq-head{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:28px;margin:0 0 .25rem}
#app .m3dq-head h3{margin:0;font-size:1rem}
.m3dq-head .btn.link{min-height:28px;font-size:.88rem}
.m3dq .m3d-grid{grid-template-columns:minmax(0,1fr) clamp(250px,34%,340px)}
.m3dq .m3d-side{padding:6px 12px;font-size:.88rem}
.m3dq .m3d-honest{margin:.25rem 0 0}
.m3dq-head .m3d-places{flex:1;margin:0}
.m3dq-head .m3d-pl.on{font-weight:inherit}
#app .m3dq-head h3,.m3dq-head .btn.link{flex:none}
.m3dq.shut .m3d-places{display:none}
.m3dq-sel{border-bottom:1px solid var(--line);margin:0 0 .4rem;padding:0 0 .2rem}
.m3df-pick{text-align:left}
.faultrows li.m3df-here{box-shadow:-6px 0 0 var(--card),-10px 0 0 var(--orange)}
/* what the model computed, drawn on the mill ("Show"): the control above the picture, the scale on
   the picture, its words first in the panel. Loose and tight (or hot) have two colours of their own */
.m3dcard .m3d-grid{grid-template-areas:"bar bar" "stage side";gap:6px 10px}
.m3dcard .m3d-stage{grid-area:stage}
.m3dcard .m3d-side{grid-area:side}
.m3d-pl[aria-disabled="true"]{color:var(--soft);border-style:dashed;background:none}
.m3d-key{position:absolute;left:8px;top:8px;max-width:17rem;display:flex;flex-direction:column;gap:2px;pointer-events:none;
background:var(--card);border:1px solid var(--line);border-radius:6px;padding:5px 9px 6px;font-size:.8rem;line-height:1.3}
.m3d-key[hidden]{display:none}
.m3dv-t{font-weight:700}
.m3d-key b{font-weight:600}
.m3dv-bar{height:9px;min-width:11rem;border-radius:2px;border:1px solid var(--soft)}
.m3dv-ends{display:flex;justify-content:space-between;gap:1rem;font-variant-numeric:tabular-nums}
.m3dv-panel{border-bottom:1px solid var(--line);margin:0 0 .45rem;padding:0 0 .15rem}
.m3d-striped{background-image:repeating-linear-gradient(135deg,transparent 0 3px,var(--card) 3px 5px)}
/* the set-up result: the pass and the colours above the picture, the coil played under it; the
   colours of the parts are those of the table (--out, --cl, --ok), grey where nothing was assessed */
.m3dcard .m3ds{--m3h:clamp(215px,29vh,480px)}
.m3dcard .m3ds .m3d-grid{grid-template-areas:"bar bar" "stage side" "play side"}
.m3ds-bar{grid-area:bar;display:flex;flex-wrap:wrap;justify-content:space-between;gap:.3rem 1rem}
.m3ds .m3d-side{height:0;min-height:100%}
.m3ds-play{grid-area:play;display:flex;align-items:center;gap:10px;min-height:36px}
.m3ds-play:empty{display:none}
.m3ds-play p{margin:0}
.m3ds-play .btn[data-m3d-act]{justify-content:center;min-width:4.6rem;min-height:32px;padding:.1rem .6rem}
.m3ds-set{display:flex;flex-wrap:wrap;align-items:center;gap:.3rem}
.m3ds-set .lab2{margin:0 .2rem 0 0;font-size:.85rem}
.m3d-pl.cur{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink);background:var(--panel);font-weight:700}
.m3ds-dot{display:inline-flex;background:none!important}
.m3ds-track{flex:1;min-width:0;position:relative;height:36px}
.m3ds-track svg{position:absolute;left:8px;width:calc(100% - 16px);top:0;height:20px}
.m3ds-track .a{fill:var(--panel)}
.m3ds-track .l{fill:none;stroke:var(--soft);stroke-width:1.5;vector-effect:non-scaling-stroke}
.m3ds-track input{position:absolute;left:0;bottom:0;width:100%;height:18px;margin:0;accent-color:var(--ink);cursor:pointer}
.m3ds-out{min-width:10.5rem;font-size:.86rem;font-variant-numeric:tabular-nums}
.m3ds-rows{list-style:none;margin:.2rem 0;padding:0}
.m3ds-rows li{padding:.2rem 0;border-top:1px solid var(--line);line-height:1.3}
.m3ds-rows li:first-child{border-top:0}
.m3ds-rows .st{margin:0 .35rem 0 0;font-size:.78rem}
.m3ds-rows .btn.link{text-align:left;font-weight:600}
.m3ds-rows li>.small{display:block}
#app .m3d .m3ds-back{margin:0 0 .2rem;font-size:.86rem}
.m3ds-dl{display:grid;grid-template-columns:auto 1fr;gap:.05rem .8rem;margin:.2rem 0 .4rem;font-variant-numeric:tabular-nums}
.m3ds-dl dt{color:var(--soft)}
.m3ds-dl dd{margin:0;font-weight:600}
.m3ds .m3d-legend .mk{width:11px;height:11px}
.m3d-stat{position:absolute;transform:translate(-50%,-50%);width:1.25rem;height:1.25rem;border-radius:50%;display:flex;align-items:center;justify-content:center;
background:var(--card);border:1.5px solid currentColor;color:var(--cl)}
.m3d-stat[data-kind="outside"]{color:var(--out)}
.m3d-lab .mk{vertical-align:-1px}
.srow.m3ds-here{box-shadow:-6px 0 0 var(--card),-10px 0 0 var(--orange)}
.srow.flash,.rmat tr.flash,.acrow.flash{animation:flash 1.6s ease-out}
.m3ds-now{position:absolute;width:0;border-left:2px solid var(--orange);pointer-events:none;z-index:2}
/* the result: the card stays in view under the result bar while the shortlist is read (its title
   scrolls away); it ends with the shortlist, as the frame .m3dpair does */
@media screen and (min-width:861px) and (min-height:600px){
.m3dpair>.m3dcard{position:sticky;top:calc(var(--m3bar,54px) - var(--m3head,60px));z-index:5;padding-bottom:8px}
.m3dpair>#shortlist,.m3dpair>#shortlist :is(.bar,.detail,button,summary,input,select){scroll-margin-top:calc(var(--m3pin,400px) + 8px)}
.m3dpair>#setup-table,.m3dpair>#setup-table :is(.srow,tr,button,summary,input,select,[tabindex]){scroll-margin-top:calc(var(--m3pin,400px) + 8px)}
}
@media screen and (min-width:1600px){
.m3dpair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:16px;align-items:start}
.m3dpair>*{grid-column:1/-1}
.m3dpair>:is(#shortlist,#setup-table){grid-column:1;grid-row:5}
.m3dpair>.m3dcard{grid-column:2;grid-row:5;top:calc(var(--m3bar,54px) + 8px);padding-bottom:12px}
.m3dpair>#shortlist,.m3dpair>#shortlist :is(.bar,.detail,button,summary,input,select){scroll-margin-top:70px}
.m3dpair>#setup-table,.m3dpair>#setup-table :is(.srow,tr,button,summary,input,select,[tabindex]){scroll-margin-top:70px}
/* beside the shortlist or the table the card is never taller than the window: the picture gives way first,
   then the panel (which scrolls) */
.m3dcard .m3d{--m3h:clamp(300px,39vh,640px);--m3s:21vh;flex:0 1 auto;min-height:0;display:flex;flex-direction:column}
.m3dcard .m3ds{--m3h:clamp(280px,36vh,640px);--m3s:21vh}
.m3dpair>.m3dcard{display:flex;flex-direction:column;max-height:max(600px,calc(100vh - var(--m3bar,54px) - 16px))}
.m3dpair>.m3dcard :is(h2,.howto,.m3d-legend,.m3d-honest,[data-m3ds-part="legend"]){flex:none}
.m3dcard .m3d-grid{display:flex;flex-direction:column;flex:0 1 auto;min-height:0}
.m3dcard .m3d-grid>:is(.m3ds-bar,.m3ds-play){flex:none}
.m3dcard .m3d-stage{flex:0 6 var(--m3h);min-height:210px}
.m3dcard .m3d-side,.m3dcard .m3ds .m3d-side{flex:0 1 var(--m3s);height:auto;max-height:none;min-height:110px}
/* step 3: the model beside the questions, in view while they scroll */
:root:has(#app .inputgrid .m3dcols){--col:clamp(1180px,calc(100vw - 48px),1880px)}
.m3dcols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.08fr);column-gap:20px;align-items:start}
.m3dcols>.m3dform{grid-column:1;grid-row:1}
.m3dcols>.m3d{grid-column:2;grid-row:1;position:sticky;top:12px;max-height:calc(100vh - 100px);overflow:auto;--m3h:clamp(260px,36vh,620px)}
.m3dcols .m3d-grid{grid-template-columns:minmax(0,1fr)}
.m3dcols .m3d-side{height:clamp(120px,17vh,250px)}
.m3dcols>.m3dq{--m3h:clamp(300px,42vh,680px)}
.m3dcols>.m3dq .m3d-grid{grid-template-columns:minmax(0,1fr)}
.m3dcols>.m3dq .m3d-side{height:auto;min-height:120px;max-height:clamp(150px,24vh,320px);padding:10px 12px;font-size:.92rem}
.m3dq-head .btn{display:none}
}
@media not all and (min-width:1600px){
/* under the open picture the kind question is set closer, so that all eleven kinds are in sight at 900 */
.m3dq:not(.shut):has(+.m3dform>.kindq){--m3h:clamp(160px,18.2vh,300px);margin-bottom:.3rem}
.m3dq:not(.shut)+.m3dform>.sheetline{margin:0}
.m3dq:not(.shut)+.m3dform>.kindq{margin-top:0;padding-top:.2rem}
.m3dq:not(.shut)+.m3dform>.kindq .kindgroup+.kindgroup{margin-top:.12rem}
.m3dq:not(.shut)+.m3dform>.kindq .chip{min-height:28px;padding-block:.05rem}
.m3dq:not(.shut)+.m3dform>.kindq .kindrow{row-gap:.15rem}
.m3dq:not(.shut)+.m3dform>.kindq .kindhead{margin-bottom:.05rem;line-height:1.3}
.m3dq.shut .m3dq-body{display:none}
.m3dq .m3ds-dl{margin:0;line-height:1.3}
}
/* above the questions the open picture stays in sight while they are answered: the question lights its place */
@media not all and (min-width:1600px){@media (min-width:861px) and (min-height:640px){
.m3dcols>.m3d:not(.shut){position:sticky;top:0;z-index:5;background:var(--card);margin-top:0;padding:4px 0 6px;box-shadow:0 1px 0 var(--line)}
.m3dcols>.m3d:not(.shut)+.m3dform :is(.q,.picks,button,input,select,summary,textarea,a){scroll-margin-top:var(--m3stick,270px)}
.m3dcols>.m3d:not(.m3dq){--m3h:clamp(150px,24vh,300px);display:flex;flex-direction:column;top:calc(-1*var(--m3top,0px))}
.m3dcols>.m3d:not(.m3dq)>.m3d-legend{order:-1;margin:0 0 .35rem}
.m3dcols>.m3d:not(.m3dq)>.m3d-places{margin-top:.35rem}
}}
/* a run computing: today's words at the left, the steps of the run and the mill running at the right.
   The card has its width from the start, so that nothing moves when the picture comes */
.running.m3dw{max-width:1500px}
.m3dw-cols{display:grid;grid-template-columns:minmax(19rem,26rem) minmax(0,1fr);gap:8px 28px;align-items:start}
/* "Taking longer than last time" may take a second line: kept free, so that the buttons below do not move */
.m3dw .wb-text{min-height:3.05em}
.m3dw-side h3{margin:.1rem 0 .3rem;font-size:1rem}
.m3dw-steps{list-style:none;margin:0 0 .7rem;padding:0;max-width:none}
.m3dw-steps li{display:flex;gap:.55rem;align-items:baseline;color:var(--soft);padding:.1rem 0;line-height:1.35}
.m3dw-dot{flex:none;width:.7rem;height:.7rem;border-radius:50%;border:2px solid var(--soft);transform:translateY(1px)}
.m3dw-steps li[data-k="done"] .m3dw-dot{background:var(--soft)}
.m3dw-steps li[data-k="now"]{color:var(--ink);font-weight:700}
.m3dw-steps li[data-k="now"] .m3dw-dot{border-color:var(--orange);background:var(--orange)}
.m3dw .m3d{margin:0;--m3h:clamp(230px,40vh,560px)}
#app .m3dw-line{margin:.5rem 0 0;font-weight:600;max-width:none}
#app .m3dw-note{margin:.1rem 0 0;max-width:none}
@media (max-width:1000px){.m3dw-cols{grid-template-columns:minmax(0,1fr)}}
/* the computed values where they act: the plates of the arrows, the scale above the picture, the list */
.m3dcard .m3d[data-m3dv-on="values"]{--m3h:clamp(260px,40vh,620px)}
.m3dval-tag{position:absolute;height:20px;box-sizing:border-box;background:var(--card);color:var(--ink);border:1px solid var(--soft);border-radius:4px;font-size:12px;font-weight:600;
line-height:18px;text-align:center;white-space:nowrap;font-variant-numeric:tabular-nums;pointer-events:auto;cursor:pointer}
.m3dval-tag:hover{border-color:var(--ink)}
.m3dval-tag.faint{border-style:dashed;color:var(--soft)}
.m3dval-tag.on{border:2px solid var(--orange);line-height:16px;color:var(--ink)}
/* the parts are pale then: their colours say nothing */
.m3dcard:has(.m3d[data-m3dv-on="values"]) :is(.howto:not(.m3dval-how),.m3d-legend,.m3ds-cols),.m3dcard:not(:has(.m3d[data-m3dv-on="values"])) .m3dval-how{display:none}
.m3dval-hints summary{cursor:pointer;width:max-content}
#app .m3dval-scale{flex:1 0 100%;max-width:none;margin:0;font-size:.84rem;color:var(--soft)}
.m3dval-scale span{white-space:nowrap}
.m3dval-scale i,.m3dval-list i{display:inline-block;flex:none;width:.7rem;height:.7rem;border-radius:2px;margin:0 .3rem 0 0}
.m3dval-list,.m3dval-hints{list-style:none;margin:.2rem 0 .4rem;padding:0;max-width:none}
.m3dval-hints li{border-left:4px solid var(--amber);padding:.1rem 0 .1rem .5rem;margin:0 0 .4rem;line-height:1.35}
.m3dval-list li{border-top:1px solid var(--line)}
.m3dval-list button{display:flex;align-items:center;gap:.2rem;width:100%;min-height:28px;padding:.1rem .2rem;border:0;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}
.m3dval-list button>span{flex:1;min-width:0;line-height:1.25}
.m3dval-list button>b{font-weight:600;font-size:.88rem;font-variant-numeric:tabular-nums;white-space:nowrap}
.m3dval-list button:hover{background:var(--panel)}
.m3dval-list li.on{box-shadow:inset 3px 0 0 var(--orange);background:var(--panel)}
.m3dval-more{padding:0 .4rem .2rem .7rem}
@media print{.m3d,.m3dcard{display:none!important}}
@media (max-width:600px){.wayrow{grid-template-columns:minmax(0,1fr)}}
/* issue 88: the first screen: the headline card and, under it (beside it from 1600 px), the first
   checks or the marks of the passes */
.headcard .screened{margin:0 0 .2rem;color:var(--soft);font-size:.95rem}
.headcard .text{margin:.1rem 0 .3rem}
.headcard .also{margin:.15rem 0}
.headcard .hlimit{font-weight:600}
.trustline{margin:.5rem 0 .2rem;font-size:.95rem}
.trustline a,.fcall a{color:var(--blue-text)}
.card .hmore{margin-bottom:0}
@media (max-width:860px){.trustline a{display:inline-flex;align-items:center;min-height:40px}}
.hmore>summary{cursor:pointer;color:var(--blue-text)}
.setup-top .stmt{margin:.5rem 0 .2rem}
.firstchecks ol{margin:.2rem 0 0;padding-left:1.6rem}
.firstchecks li{padding:.3rem 0;border-top:1px solid var(--line)}
.firstchecks li:first-child{border-top:0}
.firstchecks li::marker{font-weight:700}
.fct{font-weight:600;display:block}
.fcc{font-size:.9rem;color:var(--soft)}
.fcs{font-weight:700}.fcs::before{content:"\b7\a0"}
.fcs.s-best{color:var(--green)}.fcs.s-fits{color:var(--blue-text)}.fcs.s-weak{color:var(--amber)}.fcs.s-no{color:var(--red)}
.fcall{margin:.4rem 0 0}
.fcall a{display:inline-flex;align-items:center;min-height:40px}
.result h4[id],.result th[id]{scroll-margin-top:70px}
@media screen and (min-width:861px) and (max-width:1599px){.firstchecks li{display:list-item}.firstchecks .fct{display:inline}.firstchecks .fcc{margin-left:.5rem}}
.checklist .rowmore{margin:.1rem 0 0}
@media screen and (min-width:861px){.checklist .fct{display:inline}.checklist .fcc{margin-left:.5rem}.checklist>li{padding:.45rem 0}}
@media screen and (min-width:1600px){
.firstscreen{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:16px;align-items:stretch}
.firstscreen>:only-child{grid-column:1/-1}
}
/* the rows of the rule-based kinds: short lines side by side, the full texts in the row's fold */
.faultrows .basis{margin-left:.35rem;font-size:.9rem;font-weight:600;color:var(--amber)}
.faultrows .fwhy p,.faultrows .fdo p{margin:.1rem 0}
.rowmore>summary{cursor:pointer;color:var(--blue-text);font-size:.92rem;width:fit-content}
.rowmore .rowbody{border-left:3px solid var(--line);margin:.3rem 0;padding-left:.8rem}
@media (max-width:860px){.rowmore>summary{min-height:40px;padding:.55rem 0}}
/* the fold's title sits at the end of the row's first line and stays there; its text opens below */
@media screen and (min-width:861px){
.faultrows>li{position:relative;display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);column-gap:24px;padding:.25rem 0}
.wrap #shortlist .faultrows>li>.hname{grid-column:1/-1;max-width:none;margin:0;padding-right:17rem}
.faultrows>li>.rowmore{grid-column:1/-1}
.faultrows .rowmore>summary{position:absolute;top:.25rem;right:0}
.faultres .trustcols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:24px}
.faultres .trustcols h3{margin-top:0}
.faultres .trustcols .trust{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
.faultres .trustcols .trust>details>ul{columns:1}
.faultres .trustcols .trust>p,.faultres .trustcols .trustwrap>p{margin-bottom:0}
.faultres>#trust>h2,.faultres>#trust>.howto{display:inline-block;margin:0 .8rem .3rem 0}
.faultres>#shortlist>.howto{margin-bottom:.2rem}
.faultres>#shortlist>.faultrows{margin-top:0}
.faultres>#checknext{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:24px;align-items:start}
.faultres>#checknext>.howto{grid-column:1;margin:0}
.faultres>#checknext>details{grid-column:2;grid-row:1/span 2;margin:0}
.faultres>#checknext>details[open]{grid-column:1/-1;grid-row:3;margin-top:.5rem}
}
@media screen and (min-width:861px) and (max-width:1599px){.faultres>#trust+.card{display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:24px;align-items:start}
.faultres>#trust+.card>#delslot{grid-column:1/-1}}
@media screen and (min-width:1600px){.faultrows>li{grid-template-columns:minmax(0,5fr) minmax(0,12fr)}
.faultrows .fdo{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);column-gap:24px}}
/* beside the 3D card the list has half the width: the row keeps two columns */
@media screen and (min-width:1600px){.m3dpair .faultrows>li{grid-template-columns:minmax(0,2fr) minmax(0,3fr)}
.m3dpair .faultrows .fdo{display:block}}
/* there a tag ("Our reading: ...") that does not fit beside the name goes to the next line whole */
.m3dpair .faultrows .basis{display:inline-block}
@media print{.faultrows .rowmore:not([open]){display:none}}
@media print{.headcard .screened,.headcard .also,.trustline{font-size:9pt;margin:2px 0}.trustwrap.trust-top{max-width:420px}.headline{display:block!important}}
/* issue 88: the one-page summary, the first page of the report printed alone */
.onepage{display:none}
@media print{body.print-one>:not(.onepage){display:none!important}body.print-one>.onepage{display:block}
.onepage h1{font-size:14pt;margin:0 0 2pt}.onepage .repfront{break-after:auto}}
'''

APP_JS = r''''use strict';
/* The PhysicRoll page. Vanilla JavaScript, no external assets. Everything a person reads
   comes from the plain-language layer (physicroll.band_plain) through the API. */
(function () {
  var TOKEN = document.querySelector('meta[name="band-app-token"]').content;
  var M = null;                       // /api/meta
  var Q = {};                         // question id -> question
  var S = {
    view: 'front', step: 'see', presetId: 'foil_mill', caseFile: null, presetsExtra: [],
    wayIn: null,                      // SPEC24 package 10: 'causes' or 'setup' (front screen first)
    answers: {values: {}, origins: {}, own_mill: false, name: ''},
    touched: {}, suggested: {}, profile: 'quick', check: null, errors: {}, generalError: null,
    checkSeq: 0, run: null, runAnswers: null, summary: null, baseSummary: null,
    openCause: null, pending: {}, pendingOrigins: {}, openChecks: {}, whatif: null,
    compare: null, drawer: false, runs: [], poll: null, banner: null, productInfo: null,
    otherOpen: false,
    // what is drawn comes ONLY from the server's drawing model of the built case
    model: null, modelKey: null, modelStale: false, drawnKey: null,
    focusSel: null, editChain: null, busy: false,
    rev: 0, ctx: 0, nav: 0, appliedRev: -1, defaultsReq: 0, openReq: 0,
    // interface review package 3: runs going on (the mark on "Previous runs"), a finished run
    // whose result is not opened yet, and the browser history of the screens
    active: {}, doneRun: null, popping: false, restoring: false, bannerSpot: null
  };
  var app = document.getElementById('app');

  // ------------------------------------------------------------------ a script error (SPEC28 package 5)
  // 5.1: an error the page did not catch (window "error", "unhandledrejection", and the shared
  // .catch at the end of every request chain) shows one bar: "Part of this page failed to
  // draw…", and is sent to the app (POST /api/client-error: the error's own words and where it
  // happened, never an answer; at most 4 KiB). The app writes it to its log (desktop mode) or to
  // the window it was started from. A page in an error loop sends at most ERR_SENT_MAX reports,
  // each different message once; the app has a cap of its own.
  var ERR_SENT_MAX = 10, ERR_BYTES_MAX = 4096;
  var ERR = {sent: 0, seen: {}};
  function errText(x, n) { return String(x === null || x === undefined ? '' : x).slice(0, n); }
  function reportError(kind, err, where) {
    try {
      var e = err && typeof err === 'object' ? err : {message: err};
      var msg = errText(e.message || e.name || 'unknown error', 300);
      var key = kind + '|' + msg + '|' + (where && where.part || '');
      if (ERR.sent >= ERR_SENT_MAX || ERR.seen[key]) { return; }
      ERR.seen[key] = true; ERR.sent += 1;
      var b = {kind: kind, message: msg, view: S && S.view ? S.view : 'start'};
      if (where && where.part) { b.part = errText(where.part, 120); }
      if (where && where.source) { b.source = errText(String(where.source).replace(/^.*\//, ''), 80); }
      if (where && isFinite(where.line)) { b.line = Number(where.line); }
      if (where && isFinite(where.column)) { b.column = Number(where.column); }
      if (e.stack) { b.stack = errText(String(e.stack).split('\n').slice(0, 8).join('\n'), 1500); }
      var text = JSON.stringify(b);
      if (text.length > ERR_BYTES_MAX - 100) { delete b.stack; text = JSON.stringify(b); }
      fetch('/api/client-error', {method: 'POST', headers: {'X-Band-App-Token': TOKEN, 'Content-Type': 'application/json'}, body: text})
        .then(function (r) { return r.text(); }).then(function () { /* sent */ }, function () { /* the app does not answer: nothing more to do */ });
      if (window.console && console.error) { console.error('band app page: ' + kind + ': ' + msg); }
    } catch (ignore) { /* reporting never fails the page */ }
  }
  var ERR_BAR = '<p><span><strong>Part of this page failed to draw.</strong> Your answers and runs are safe. Reload the page.</span>' +
    '<button type="button" class="btn primary" data-reload="1">Reload the page</button></p>';
  function showErrBar() {
    var b = document.getElementById('errbar');
    if (!b) {
      b = document.createElement('div'); b.id = 'errbar'; b.className = 'errbar'; b.setAttribute('role', 'alert');
      document.body.insertBefore(b, app);
    }
    if (b.innerHTML !== ERR_BAR) { b.innerHTML = ERR_BAR; }
    errBarHeight();
  }
  // the result's own sticky bar stays below the error bar (both stay at the top)
  function errBarHeight() {
    var b = document.getElementById('errbar');
    if (b) { document.body.classList.add('has-errbar'); document.documentElement.style.setProperty('--errbar-h', b.offsetHeight + 'px'); }
  }
  window.addEventListener('resize', errBarHeight);
  // the shared end of every request chain (and the window's own error events)
  function pageFailed(err, where) { reportError(where && where.kind || 'error', err, where); showErrBar(); }
  window.addEventListener('error', function (e) {
    if (e.target && e.target !== window) { return; }          // a file that did not load, not a script error
    pageFailed(e.error || e.message, {kind: 'error', source: e.filename, line: e.lineno, column: e.colno});
  });
  window.addEventListener('unhandledrejection', function (e) { pageFailed(e.reason, {kind: 'rejection'}); });
  // 5.2: one part of a result (a card, an add-on card) that fails to draw is a small card in
  // its place; the rest of the result is drawn as it is
  function partFailed(title, err) {
    reportError('part', err, {part: title});
    return '<section class="card partfail" role="note"><p>This part could not be drawn: <strong>' + esc(title) + '</strong>. The full report has it.</p></section>';
  }
  // issue 100: the parts the app itself could not form (named in the summary; the rest is drawn)
  function failedParts(sum) {
    return (Array.isArray(sum.failed_parts) ? sum.failed_parts : []).map(function (t) {
      return '<section class="card partfail" role="note"><p>' + esc(t) + '</p></section>';
    }).join('');
  }
  function drawPart(title, fn) { try { return fn(); } catch (err) { return partFailed(title, err); } }

  // ------------------------------------------------------------------ helpers
  function esc(s) {
    return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) {
      return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
    });
  }
  function isNum(x) { return typeof x === 'number' && isFinite(x); }
  function sig(x, n) {
    if (!isNum(x)) { return '–'; }
    if (x === 0) { return '0'; }
    var d = Math.max(0, (n || 3) - 1 - Math.floor(Math.log10(Math.abs(x))));
    var v = Number(x.toFixed(Math.min(d, 10)));
    return v.toLocaleString('en-GB', {maximumFractionDigits: Math.min(d, 10)});
  }
  function um(m) { return isNum(m) ? sig(m * 1e6, 3) + ' µm' : '–'; }
  // a small length (a tolerance, a band width) in mm without rounding it away: 0.05 mm, 13 mm
  function mmSmall(m) { if (!isNum(m)) { return '–'; } var x = m * 1000; return (Math.abs(x) >= 10 ? Math.round(x).toLocaleString('en-GB') : sig(x, 2)) + ' mm'; }
  function mmInt(m) { return isNum(m) ? Math.round(m * 1000).toLocaleString('en-GB') + ' mm' : '–'; }
  function gauge(m) {
    if (!isNum(m)) { return '–'; }
    return m < 1e-3 ? sig(m * 1e6, 3) + ' µm' : sig(m * 1e3, 3) + ' mm';
  }
  function mpm(ms) { return isNum(ms) ? sig(ms * 60, 3) + ' m/min' : '–'; }
  function degc(c) { return isNum(c) ? Math.round(c) + ' °C' : '–'; }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
  function el(sel) { return app.querySelector(sel); }
  // issue 88, family 4: how to read a card, a table or a chart: one short text and, where it has
  // more to say, every point in the fold behind it. "key" keeps the fold open over a redraw,
  // "about" says to a screen reader what it reads. A summary stored before revision 12 has no
  // points: its one long text stands as it was.
  function howTo(text, points, key, about) {
    var p = '<p class="howto">' + esc(text) + '</p>';
    if (!points || !points.length) { return p; }
    key = 'how_' + key;
    return '<div class="howbox">' + p + ' <details class="howmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>How to read this<span class="sr">: ' + esc(about) + '</span></summary><ul class="small">' +
      points.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details></div>';
  }

  // SPEC28 package 3: the summaries this page reads: schema name -> the highest revision it was
  // written for (band_plain.SCHEMA and SCHEMA_REVISION; tests/test_band_app_schema.py keeps them
  // equal). A summary stored without "schema_revision" is revision 1. Any other summary (another
  // name, a higher revision) is not drawn: its run opens with its report and files only.
  // Revision 2 (SPEC28 package 8) only adds keys, so revision 1 and unversioned summaries open
  // as before. Revision 3 (SPEC28 package 9) adds room_share and friction_ends (the controls that
  // need them are drawn only where a summary has them). Revision 4 (SPEC28 package 10) adds the
  // chart points of the tail tables (a row and its point mark each other only where it has them).
  var SUMMARY_READS = {'physicroll.band_plain.v1': 17};
  function summaryReadable(sum) {
    if (!sum || typeof sum !== 'object' || typeof sum.schema !== 'string' ||
        !Object.prototype.hasOwnProperty.call(SUMMARY_READS, sum.schema)) { return false; }
    var rev = sum.schema_revision === undefined ? 1 : sum.schema_revision;
    return typeof rev === 'number' && rev % 1 === 0 && rev >= 1 && rev <= SUMMARY_READS[sum.schema];
  }

  function api(method, path, body) {
    var opt = {method: method, headers: {'X-Band-App-Token': TOKEN}};
    if (body !== undefined) {
      opt.headers['Content-Type'] = 'application/json';
      opt.body = JSON.stringify(body);
    }
    // SPEC28 4.6 (O20): a time limit on every request; a request given up is "no answer"
    var ctl = window.AbortController ? new AbortController() : null, timer = null;
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, limitFor(method, path)); }
    return fetch(path, opt).then(function (r) {
      return r.json().then(function (d) { return {status: r.status, data: d}; },
                          function () { if (ctl && ctl.signal.aborted) { throw new Error('time limit'); } return {status: r.status, data: {}}; });
    }).then(function (res) {
      if (timer) { clearTimeout(timer); }
      // SPEC28 4.2: the app was restarted (a new session token): the page reloads itself once
      if (res.status === 403 && res.data && res.data.error && res.data.error.code === 'token') { return tokenRefused(); }
      connBack();
      return res;
    }, function () {
      if (timer) { clearTimeout(timer); }
      connLost();
      return {status: 0, data: {error: {text: NO_ANSWER_TEXT}}};
    });
  }
  // ------------------------------------------------------------------ the connection (SPEC28 package 4)
  // time limits (O20): 60 s for the questions read at start, 15 s for each look at a run, 20 s
  // for everything else (checks, edits, starts, lists, files)
  var LIMIT_MS = {meta: 60000, poll: 15000, other: 20000};
  function limitFor(method, path) {
    if (path === '/api/meta') { return LIMIT_MS.meta; }
    if (method === 'GET' && /^\/api\/runs\/[0-9a-f]{32}$/.test(path)) { return LIMIT_MS.poll; }
    return LIMIT_MS.other;
  }
  var NO_ANSWER_TEXT = 'The app does not answer. This page tries again by itself.';
  // 4.1: while the app does not answer, a bar says so and the page asks again after 1, 2, 4 and
  // 8 s, then every 15 s, without end; what waited for it goes on when it answers
  var CONN = {down: false, restarted: false, tries: 0, timer: null, probing: false, then: {}};
  function retryDelay(n) { return [1000, 2000, 4000, 8000][n] || 15000; }
  function connLost() {
    if (S.stopped) { return; }                // SPEC28 7.2: the app was quit from this page
    if (!CONN.down) { CONN.down = true; CONN.tries = 0; paintConn(); paintMark(); }
    if (!CONN.timer && !CONN.probing) { CONN.timer = setTimeout(probe, retryDelay(CONN.tries)); }
  }
  function probe() {
    CONN.timer = null; CONN.probing = true; CONN.tries += 1;
    api('GET', '/api/runs?limit=1').then(function (r) { CONN.probing = false; if (r.status === 0) { connLost(); } }).catch(pageFailed);
  }
  function connBack() {
    if (!CONN.down) { return; }
    CONN.down = false; CONN.tries = 0;
    if (CONN.timer) { clearTimeout(CONN.timer); CONN.timer = null; }
    paintConn(); paintMark();
    var then = CONN.then; CONN.then = {};
    Object.keys(then).forEach(function (k) { then[k](); });
  }
  // what to do when the app answers again (one task per name: the last one asked for)
  function whenBack(name, fn) { CONN.then[name] = fn; }
  function paintConn() {
    var b = document.getElementById('connbar');
    if (!b) { return; }
    var html = CONN.restarted === 'reloading' ? '<p><span><strong>The app was restarted.</strong> Reloading this page…</span></p>' :
      CONN.restarted ? '<p><span><strong>The app was restarted.</strong> Reload this page to go on.</span><button type="button" class="btn primary" data-reload="1">Reload the page</button></p>' :
      CONN.down ? '<p><span><strong>The app does not answer.</strong> Trying again…</span><span class="small">If you closed the app, start it again. Your answers stay on this page.</span></p>' : '';
    if (b.innerHTML !== html) { b.innerHTML = html; }
    // a view that says it in its own line (a run being opened or waited for) shows no bar
    var own = document.getElementById('run-conn');
    b.hidden = !html || (!CONN.restarted && !!own && !own.hidden);
  }
  // 4.2: a refused session token means the app was restarted. The unsent answers are saved and,
  // after a moment that says so, the page reloads once (the drawer opens again if it was open); a
  // second refusal within 10 s of that reload asks the person to reload (no loop)
  // the mark of that reload is kept with the unsent answers (ssGet, ssSet: session storage,
  // this tab only; without it the page asks instead of reloading)
  function reloadMark() {
    var m = ssGet();
    return m && m.reloaded && isNum(m.reloaded.at) ? m.reloaded : null;
  }
  function tokenRefused() {
    if (!CONN.reloading && !S.stopped) {
      CONN.reloading = true;
      var last = reloadMark(), kept = false;
      if (!last || Date.now() - last.at > 10000) {
        if (persistTimer) { clearTimeout(persistTimer); }
        persistNow();
        var mark = {at: Date.now(), drawer: !!S.drawer}, saved = ssGet() || {};
        saved.reloaded = mark; ssSet(saved);
        var back = reloadMark(); kept = !!back && back.at === mark.at;
      }
      CONN.down = false; CONN.restarted = kept ? 'reloading' : true; paintConn(); paintMark();
      if (kept) { setTimeout(function () { window.location.reload(); }, 400); }
    }
    return new Promise(function () { /* the page reloads or asks to: this reply is not used */ });
  }
  // after a reload made by a refused token: the drawer opens again if it was open
  function afterReload() {
    var m = reloadMark();
    return m && Date.now() - m.at < 10000 ? m : null;
  }
  // 4.3: the id of one start, sent again unchanged when the start is retried
  function requestId() {
    var a = new Uint8Array(12), out = '';
    try { window.crypto.getRandomValues(a); } catch (err) { for (var j = 0; j < a.length; j++) { a[j] = Math.floor(Math.random() * 256); } }
    for (var i = 0; i < a.length; i++) { out += ('0' + a[i].toString(16)).slice(-2); }
    return out;
  }
  // a start (a run, a what-if, an update, a rerun, the second step): one id; sent again with the
  // same id while it gets no answer and the person stays where they pressed it (the app starts it
  // once); onWait(true) while it waits for the app, onWait(false) when it answers
  function startCall(path, b, nav, onWait) {
    b.request_id = requestId();
    var n = 0;
    return new Promise(function (resolve) {
      (function send() {
        api('POST', path, b).then(function (r) {
          if (r.status !== 0 || nav !== S.nav) { if (onWait && n) { onWait(false); } resolve(r); return; }
          if (onWait) { onWait(true); }
          setTimeout(send, retryDelay(n++));
        }).catch(pageFailed);
      })();
    });
  }
  // ------------------------------------------------------------------ unsent answers (package 3)
  // finding 10: the answers not yet run and the screen are kept in the browser's session storage
  // (this tab only, gone when it closes) and given back after a reload. Nothing else is stored;
  // every access may fail (storage off, private mode): the page then works the same without it.
  var STORE_KEY = 'physicroll-band-app-unsent-v1';
  function ssGet() {
    try { var t = window.sessionStorage.getItem(STORE_KEY); return t ? JSON.parse(t) : null; } catch (err) { return null; }
  }
  function ssSet(obj) { try { window.sessionStorage.setItem(STORE_KEY, JSON.stringify(obj)); } catch (err) { /* no storage */ } }
  function ssDel() { try { window.sessionStorage.removeItem(STORE_KEY); } catch (err) { /* no storage */ } }
  var persistTimer = null;
  // issue 100: a run was started from these answers: they are the run's now, no longer unsent
  function answersRan(rev) {
    if (rev !== S.rev) { return; }        // changed since the start: still unsent
    S.ranRev = rev;
    if (persistTimer) { clearTimeout(persistTimer); persistTimer = null; }
    ssDel();
  }
  function schedulePersist() {
    if (S.restoring || !M) { return; }
    if (persistTimer) { clearTimeout(persistTimer); }
    persistTimer = setTimeout(persistNow, 250);
  }
  function persistNow() {
    persistTimer = null;
    if (S.restoring || !M) { return; }
    var own = {}, origins = {};
    Object.keys(S.touched).forEach(function (k) {
      if (!Q[k]) { return; }
      own[k] = S.answers.values[k] === undefined ? null : S.answers.values[k];
      if (S.answers.origins[k]) { origins[k] = S.answers.origins[k]; }
    });
    var pid = S.presetId, ref = null;
    try { ref = preset().ref || null; } catch (err) { ref = null; }
    // pull request 12 review: the answers one answer sets (alloy_stated) are touched answers and
    // saved as such; which of them were set that way, and the flow-stress estimate's mark as it
    // is (true, false or not set: each draws differently), are kept with them
    var pfe = S.answers.pass_flow_stress_estimated;
    var before = ssGet();                 // SPEC28 4.2: the mark of a reload made by a restart stays
    // issue 100: answers unchanged since their run was started are not "not run yet"
    ssSet({v: 1, ran: S.ranRev === S.rev ? true : undefined, reloaded: before && before.reloaded ? before.reloaded : undefined, way: S.wayIn, step: S.step, preset: pid, preset_run: ref && ref.run ? ref.run : null, profile: S.profile,
      values: own, origins: origins, own_mill: !!S.answers.own_mill, name: S.answers.name || '',
      dependent: Object.keys(S.dependent || {}).filter(function (k) { return S.touched[k]; }),
      flow_estimated: pfe === true || pfe === false ? pfe : null,
      setup_view: S.setupView || null,          // SPEC28 package 9: a display choice, kept with the unsent answers
      view3d: V3.on ? true : undefined,         // issue 97: the 3D view, a display choice kept the same way
      view3d_shut: V3.on && V3.shut ? true : undefined});   // its picture folded away in steps 1 and 2
  }
  // a stored answer is put back only in a shape the question takes; the server then checks the
  // whole as it checks typing, and an answer it refuses is dropped, not applied
  function shapeOk(q, v) {
    if (v === null) { return true; }
    if (q.kind === 'number') { return isNum(v); }
    if (q.kind === 'yesno') { return typeof v === 'boolean'; }
    if (q.kind === 'choice') { return q.choices.some(function (c) { return same(c.value, v); }); }
    if (q.kind === 'text') { return typeof v === 'string' && v.length <= 2000; }
    if (q.kind === 'positions' || q.kind === 'numbers' || q.kind === 'nozzles') { return Array.isArray(v) && v.every(function (x) { return isNum(x) || (Array.isArray(x) && x.every(isNum)); }); }
    if (q.kind === 'list') { return Array.isArray(v) && v.every(function (r) { return r && typeof r === 'object' && !Array.isArray(r); }); }
    return false;
  }
  // (a promise of) {restored: n, dropped: [question words], lost_file: bool}, or null
  function restoreUnsent(saved) {
    if (!saved || saved.v !== 1 || typeof saved.values !== 'object' || !saved.values) { return Promise.resolve(null); }
    S.restoring = true;
    var info = {restored: 0, dropped: [], lost_file: false, ran: !!saved.ran};
    var start;
    if (saved.preset === 'case_file') { info.lost_file = true; start = Promise.resolve(false); }
    else if (saved.preset_run && /^[0-9a-f]{32}$/.test(String(saved.preset_run))) {
      start = api('GET', '/api/runs/' + saved.preset_run + '/reopen').then(function (r) {
        if (r.status !== 200) { return false; }
        var ro = r.data;
        if (ro.preset_info) { var inf = ro.preset_info; inf.id = 'run_' + saved.preset_run; inf.ref = ro.preset; S.presetsExtra.push(inf); setPreset(inf.id); }
        else if (M.presets.some(function (p) { return p.id === ro.preset; })) { setPreset(ro.preset); }
        else { return false; }
        return true;
      });
    } else if (M.presets.some(function (p) { return p.id === saved.preset; })) { setPreset(saved.preset); start = Promise.resolve(true); }
    else if (saved.preset === S.presetId) { start = Promise.resolve(true); }
    else { info.lost_preset = true; start = Promise.resolve(false); }   // never put on another mill
    return start.then(function (ok) {
      if (!ok) { S.restoring = false; return info.lost_file || info.lost_preset ? info : null; }
      var ids = [];
      Object.keys(saved.values).forEach(function (k) {
        var q = Q[k], v = saved.values[k];
        if (!q || !shapeOk(q, v)) { info.dropped.push(q ? qWord(q) : k); return; }
        S.answers.values[k] = v === null && q.origin_tracked ? clone(pv(k)) : v;
        var o = saved.origins && saved.origins[k];
        // a stored "preset" on a value other than the starting point's comes back "estimated"
        if (q.origin_tracked) { S.answers.origins[k] = originFor(k, ['measured', 'estimated', 'preset'].indexOf(o) >= 0 ? o : 'estimated'); }
        else if (o === 'product' && k === 'recipe_product_gauge') { S.answers.origins[k] = o; }
        if (o === 'gauge' && k === 'doubled') { S.answers.origins[k] = o; }
        S.touched[k] = true; ids.push(k);
      });
      S.dependent = {};
      (Array.isArray(saved.dependent) ? saved.dependent : []).forEach(function (k) { if (Q[k] && S.touched[k]) { S.dependent[k] = true; } });
      if (typeof saved.name === 'string') { S.answers.name = saved.name.slice(0, 200); }
      S.answers.own_mill = saved.own_mill === true;
      if (saved.flow_estimated === true || saved.flow_estimated === false) { S.answers.pass_flow_stress_estimated = saved.flow_estimated; }
      if (saved.profile === 'quick' || saved.profile === 'detailed') { S.profile = saved.profile; }
      if (['pass', 'route', 'both'].indexOf(saved.setup_view) >= 0) { S.setupView = saved.setup_view; }
      if (saved.way && M.ways_in.some(function (w) { return w.id === saved.way; })) { S.wayIn = saved.way; }
      touch();
      return dropRefused(ids, info, 0);
    }).then(function (res) { S.restoring = false; if (res && res.ran) { S.ranRev = S.rev; } S.banner = null; S.bannerBack = null; schedulePersist(); return res; },
      function () { S.restoring = false; return null; });
  }
  function dropRefused(ids, info, n) {
    // nothing restored to test (no answer of the person's in the store): no check is sent; the
    // screen the address opens checks its own inputs (a step), or needs none (a run)
    if (!ids.length) { info.restored = 0; return Promise.resolve(info); }
    // SPEC28 4.5: on the set-up path without a product the app refuses every check: the restored
    // answers are checked with the first check, when a product is chosen
    if (checkHeld()) { info.restored = ids.filter(function (k) { return !(S.dependent && S.dependent[k]); }).length; return Promise.resolve(info); }
    return api('POST', '/api/case/check', body()).then(function (r) {
      var q = r.status === 400 && r.data.error ? r.data.error.question : null;
      if (q && ids.indexOf(q) >= 0 && n < 40) {
        // the server does not accept this stored answer: dropped, back to the starting point's
        S.answers.values[q] = clone(pv(q));
        if (Q[q].origin_tracked) { S.answers.origins[q] = 'preset'; }
        delete S.touched[q]; ids.splice(ids.indexOf(q), 1); info.dropped.push(qWord(Q[q]));
        touch();
        return dropRefused(ids, info, n + 1);
      }
      info.restored = ids.filter(function (k) { return !(S.dependent && S.dependent[k]); }).length;   // answers the person gave
      return info;
    });
  }
  // a count of the answers the person gave that a change of starting point would replace: an
  // answer they touched that differs from the starting point's own value (a typical mill keeps
  // the answers of the first two steps)
  function givenCount(targetKind) {
    var p = preset(), n = 0;
    Object.keys(S.touched).forEach(function (k) {
      // an answer set by another answer (alloy_stated by the alloy) is not one more answer given
      if (!Q[k] || (S.dependent && S.dependent[k])) { return; }
      var a = S.answers.values[k], b = p.answers.values[k];
      // package 4: a value marked "measured" (its origin changed, the value not) is an answer too
      var oa = S.answers.origins[k] || 'preset', ob = (p.answers.origins || {})[k] || 'preset';
      if (same(a === undefined ? null : a, b === undefined ? null : b) && (!Q[k].origin_tracked || oa === ob)) { return; }
      if (targetKind === 'mill' && ['see', 'rolling'].indexOf(stepOf(k)) >= 0) { return; }
      n += 1;
    });
    return n;
  }

  // ------------------------------------------------------------------ history (package 3)
  // finding 10: one history entry for the front screen, each step and each result (by run id),
  // so Back and Forward move one screen; the address reopens that screen after a reload
  function stateUrl(st) {
    return st.screen === 'run' ? '?run=' + st.id : st.screen === 'step' ? '?way=' + st.way + '&step=' + st.step : location.pathname;
  }
  function histSet(st) {
    if (S.popping || !window.history || !history.pushState) { return; }
    var cur = history.state;
    try {
      if (S.histInit && cur && cur.screen === st.screen && cur.id === st.id && cur.way === st.way && cur.step === st.step) { return; }
      if (!S.histInit) { history.replaceState(st, '', stateUrl(st)); S.histInit = true; } else { history.pushState(st, '', stateUrl(st)); }
    } catch (err) { /* history not available */ }
  }
  function stateFromUrl() {
    var q = {};
    String(location.search || '').replace(/^\?/, '').split('&').forEach(function (kv) { var i = kv.indexOf('='); if (i > 0) { q[decodeURIComponent(kv.slice(0, i))] = decodeURIComponent(kv.slice(i + 1)); } });
    if (q.run && /^[0-9a-f]{32}$/.test(q.run)) { return {screen: 'run', id: q.run}; }
    if (q.way && q.step) { return {screen: 'step', way: q.way, step: q.step}; }
    return {screen: 'front'};
  }
  function goState(st) {
    S.popping = true;
    try {
      if (st && st.screen === 'run' && st.id) { openRun(st.id); }
      else if (st && st.screen === 'step' && M.ways_in.some(function (w) { return w.id === st.way; })) {
        if (S.wayIn !== st.way) { S.wayIn = st.way; touch(); scheduleCheck(); }
        goStep(stepIds().indexOf(st.step) >= 0 ? st.step : stepIds()[0]);
      } else { stopPoll(); renderFront(); }
    } finally { S.popping = false; }
  }
  window.addEventListener('popstate', function (e) { if (M) { S.drawer = false; renderDrawer(); goState(e.state || stateFromUrl()); } });

  // ------------------------------------------------------------------ a question first (package 3)
  // a real dialog that takes the focus and gives it back to the control used; Escape or
  // "Keep" answers no. Without dialog support the browser's own confirm is used.
  function askFirst(text, yes, no, back) {
    var ret = back || document.activeElement;
    return new Promise(function (resolve) {
      var dlg = document.createElement('dialog');
      if (!dlg.showModal) { resolve(window.confirm(text)); return; }
      dlg.className = 'ask'; dlg.setAttribute('role', 'alertdialog'); dlg.setAttribute('aria-labelledby', 'ask-t');
      dlg.innerHTML = '<p id="ask-t">' + esc(text) + '</p><div class="askbtns"><button type="button" class="btn" data-ask-no="1">' + esc(no) + '</button>' +
        '<button type="button" class="btn primary" data-ask-yes="1">' + esc(yes) + '</button></div>';
      document.body.appendChild(dlg);
      var done = false;
      function finish(v) {
        if (done) { return; } done = true;
        if (dlg.open) { dlg.close(); } dlg.remove();
        if (ret && ret.isConnected && ret.focus) { ret.focus({preventScroll: true}); }
        resolve(v);
      }
      dlg.querySelector('[data-ask-yes]').addEventListener('click', function () { finish(true); });
      dlg.querySelector('[data-ask-no]').addEventListener('click', function () { finish(false); });
      dlg.addEventListener('cancel', function (e) { e.preventDefault(); finish(false); });
      dlg.showModal();
      dlg.querySelector('[data-ask-no]').focus();
    });
  }
  function answersWord(n) { return n + ' answer' + (n === 1 ? '' : 's'); }

  function apiBlob(path) {
    // SPEC28 4.6: a file of a run has the time limit of the other requests
    var ctl = window.AbortController ? new AbortController() : null, timer = null, opt = {headers: {'X-Band-App-Token': TOKEN}};
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, LIMIT_MS.other); }
    return fetch(path, opt).then(function (r) {
      if (!r.ok) { throw new Error('not available'); }
      return r.blob();
    }).then(function (b) { if (timer) { clearTimeout(timer); } return b; }, function (err) { if (timer) { clearTimeout(timer); } throw err; });
  }

  // ------------------------------------------------------------------ answers
  function preset() {
    // never fall back silently to another mill: an unknown id is an error the page shows
    var all = M.presets.concat(S.presetsExtra);
    for (var i = 0; i < all.length; i++) { if (all[i].id === S.presetId) { return all[i]; } }
    throw new Error('unknown starting point ' + S.presetId);
  }
  function pv(id) { var v = preset().answers.values[id]; return v === undefined ? null : v; }
  function val(id) { var v = S.answers.values[id]; return v === undefined ? null : v; }
  // a question with a condition (for example the Tome-form hardening values) shows only when
  // the answer it depends on has one of the listed values
  function visible(q) { return shown(q) && (!q.show_if || q.show_if.values.indexOf(val(q.show_if.question)) >= 0) && (!q.show_rule || showRule(q.show_rule)) && kindShow(q); }
  // issue 101: for one kind of fault a question can wait for another answer (null: not answered)
  function kindShow(q) { var s = q.kind_show && !isSetup() ? q.kind_show[faultKind()] : null; return !s || s.values.indexOf(val(s.question)) >= 0; }
  // issue 95 rank 9: battery foil only, or a product annealed after the last pass only, soft or
  // partly (the engine's own lists; a temper that is still the starting point's is no answer)
  function showRule(rule) {
    var R = M.setup_addon_groups[0].show_rules, p = val('product'), battery = R.battery.indexOf(p) >= 0;
    if (rule === 'battery_foil') { return battery; }
    if (battery) { return rule === 'battery_or_annealed'; }
    var t = S.answers.origins.temper === 'preset' ? '' : String(val('temper') || '').replace(/-/g, ' ').trim().replace(/\s+/g, ' ').toLowerCase();
    return t ? R.soft_tempers.indexOf(t) >= 0 || R.partial_tempers.indexOf(t) >= 0 || new RegExp(R.partial_pattern).test(t) :
      R.always_annealed.indexOf(p) >= 0 || R.always_partly_annealed.indexOf(p) >= 0;
  }
  function shown(q) {
    if (q.unknown !== 'preset') { return true; }
    var vals = preset().answers.values;
    if (Object.prototype.hasOwnProperty.call(vals, q.id)) { return true; }
    var key = q.key;
    for (var i = 0; i < M.sections.length; i++) {
      var sec = M.sections[i];
      if (key.indexOf(sec + '.') === 0) {
        var parent = sec.split('.').slice(0, -1).join('.');
        if (!parent) { return true; }
        for (var k in vals) {
          if (Q[k] && Q[k].key.indexOf(parent + '.') === 0) { return true; }
        }
      }
    }
    return false;
  }
  // pull request 12 review: origin "preset" means "the starting point's value" (the case then
  // takes that value whatever the field holds); on any other value it would make the run compute
  // with the typical value while the field shows another, so there it is "estimated"
  function originFor(id, o) {
    return o === 'preset' && Q[id] && Q[id].origin_tracked && !same(val(id), pv(id)) ? 'estimated' : o;
  }
  // the mill modulus of the whole stand and the housing stiffness say the same stand twice: giving
  // one sets the other back to the starting point's (the check says what follows from it)
  var TWIN = {stretch_modulus: 'mill_modulus', mill_modulus: 'stretch_modulus'};
  function onlyOne(id) {
    var t = TWIN[id];
    if (!t || !Q[t] || (S.answers.origins[t] || 'preset') === 'preset') { return; }
    S.answers.values[t] = clone(pv(t)); S.answers.origins[t] = 'preset'; S.touched[t] = true;
    if (S.provBack) { delete S.provBack[t]; }
    var inp = document.getElementById('f-in-' + t);
    if (inp) { inp.value = pv(t) === null ? '' : pv(t); }
    paintProv(t); paintTypical(t);
  }
  function setVal(id, v, opts) {
    var q = Q[id];
    opts = opts || {};
    S.touched[id] = true;
    if (S.dependent) { delete S.dependent[id]; }        // answered by the person now
    delete S.suggested[id];
    if (S.typicalFill && !opts.typical) { delete S.typicalFill[id]; }   // SPEC29 package 19: typed, the person's own
    // SPEC26 review: a flow stress typed on the pass question is the person's own (the
    // estimate's mark taken from a route row goes)
    if (id === 'flow_stress' && !opts.fromEstimate) {
      S.answers.pass_flow_stress_estimated = false;
      var pe = app.querySelector('#f-q-flow_stress .pestim'); if (pe) { pe.remove(); }
    }
    if (q.origin_tracked) {
      if (v === null || v === '' || (Array.isArray(v) && !v.length && pv(id) !== null)) {
        S.answers.values[id] = clone(pv(id));
        S.answers.origins[id] = 'preset';
      } else {
        S.answers.values[id] = v;
        var o = S.answers.origins[id];
        S.answers.origins[id] = opts.origin || (o && o !== 'preset' && o !== 'gauge' ? o : 'estimated');
        if (S.provBack) { delete S.provBack[id]; }       // an edit: "measured" undoes to "estimated"
        if (!opts.both) { onlyOne(id); }
      }
      // the "where this value comes from" control of the field follows at once (it was drawn
      // before the value changed; the side panel already counts the new origin)
      paintProv(id);
      paintTypical(id);
    } else {
      S.answers.values[id] = (v === '' ? null : v);
      if (S.answers.origins[id] === 'product') { delete S.answers.origins[id]; }   // typed: the person's own
    }
    if (id === 'alloy' || id === 'temper') {
      S.answers.values.alloy_stated = true;
      S.answers.origins.alloy_stated = 'estimated';
      // pull request 12 review: a touched answer (saved, restored and sent like any other); set by
      // the alloy or temper, so not counted as one more answer the person gave
      S.dependent = S.dependent || {};
      if (!S.touched.alloy_stated || S.dependent.alloy_stated) { S.dependent.alloy_stated = true; }
      S.touched.alloy_stated = true;
    }
    touch();
    scheduleCheck();
    m3dqSoon();                           // issue 97: the picture of steps 1 and 2, only with the 3D view on
  }
  function family() {
    var o = val('orientation');
    if (o === 'longitudinal') { return 'lengthwise'; }
    if (o) { return 'transverse'; }
    return null;
  }
  function isFoil() { var g = val('exit_gauge'); return isNum(g) && g < 100; }
  function obsVisible(q, askFirstOnly) {
    // issue 100: a question of another step the kind also asks here ("rolled doubled?" for holes)
    if (q.also_kinds && q.also_kinds.indexOf(faultKind()) >= 0) { return askFirstOnly === undefined && visible(q); }
    if (q.step !== 'see' || q.id === 'orientation' || q.id === 'fault_kind') { return false; }
    // issue 95 (rank 2): only the questions of the kind of fault chosen; another kind than
    // bands has no direction of the marks, only its own questions (and "Before it started")
    var fk = faultKind();
    if (q.fault_kinds && q.fault_kinds.indexOf(fk) < 0) { return false; }
    if (fk !== 'bands') { return askFirstOnly === undefined && visible(q); }
    if (askFirstOnly !== undefined && q.ask_first !== askFirstOnly) { return false; }
    var f = family();
    if (q.family === 'both') { return true; }
    if (q.family === 'foil') { return f !== 'transverse' && (isFoil() || f === null); }
    return f === null || q.family === f;
  }
  function askFirstUnknown() {
    var n = 0, total = 0;
    M.questions.forEach(function (q) {
      if (q.step === 'see' && q.ask_first && (q.id === 'orientation' || obsVisible(q, true))) {
        total += 1;
        var v = val(q.id);
        if (v === null || (Array.isArray(v) && !v.length)) { n += 1; }
      }
    });
    return {unknown: n, total: total};
  }
  // the drawing model: the last one the server computed from the built case (or the starting
  // point's own, before the first check); never computed here
  function model() { return S.model || preset().model; }
  function modelKey() { return S.model ? S.modelKey : preset().model_key; }
  // SPEC24 package 10: the way in ("What do you want to solve?") and its steps
  function way() { return S.wayIn || 'causes'; }
  function isSetup() { return S.wayIn === 'setup'; }
  // a question as the way in names it (finding 9: "the pass under study" on the set-up path)
  function qHelp(q) { var kw = kindWords(q); if (kw) { return kw.help; } var w = isSetup() && M.setup_words.helps ? M.setup_words.helps[q.id] : null; return w || q.help; }
  // issue 88, family 9: the rest of a help (why it matters, what the tool does without the value,
  // published figures), in the fold directly under the help it belongs to
  function qMore(q) {
    var kw = kindWords(q), w = M.setup_words;
    if (kw) { return kw.help_more || ''; }
    if (isSetup() && q.id === 'product') { return w.product_help_more || ''; }
    if (isSetup() && w.helps && w.helps[q.id]) { return (w.helps_more || {})[q.id] || ''; }
    return q.help_more || '';
  }
  // the help of a question as it is drawn: "text" and "more" are given where the form has its own
  function helpHtml(q, prefix, text, more) {
    var key = 'help_' + prefix + '_' + q.id;
    return '<div class="helpbox"><p class="help" id="' + prefix + '-h-' + q.id + '">' + esc(text) + '</p>' +
      (more ? ' <details class="qmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>More about this question<span class="sr">: ' + esc(qWord(q)) + '</span></summary><p>' + esc(more) + '</p></details>' : '') + '</div>';
  }
  function qWord(q) {
    if (q.id === 'route' && isPropose()) { return M.recipe_route_wording; }     // SPEC27 package 7
    var kw = kindWords(q); if (kw) { return kw.wording; }
    var w = isSetup() && M.setup_words.wordings ? M.setup_words.wordings[q.id] : null; return w || q.wording;
  }
  // issue 95 (rank 2): "What kind of fault is it?" (nothing chosen is bands); a reused question
  // of step 1 asked in the words of the kind chosen (one stored answer)
  function faultKind() { return isSetup() ? 'bands' : (val('fault_kind') || 'bands'); }
  function kindWords(q) { var k = faultKind(); return k !== 'bands' && q.kind_words && q.kind_words[k] ? q.kind_words[k] : null; }
  function kindUnknown() {
    var n = 0, total = 0;
    M.questions.forEach(function (q) {
      if (obsVisible(q) && q.group !== 'Before it started') { total += 1; var v = val(q.id); if (v === null || (Array.isArray(v) && !v.length)) { n += 1; } }
    });
    return {unknown: n, total: total};
  }
  function stepIds() { return isSetup() ? M.setup_steps.slice() : ['see', 'rolling', 'mill']; }
  // the step a question is shown on: on the set-up path "What the product must meet" sits at the
  // end of "What are you rolling?" (SPEC24 package 10 review)
  function stepOf(id) { return isSetup() && M.setup_addon_groups[0].questions.indexOf(id) >= 0 ? 'rolling' : Q[id].step; }
  function body() {
    var p = preset();
    S.answers.way_in = way();
    var b = {preset: p.ref || S.presetId, answers: S.answers};
    if (S.presetId === 'case_file') { b.case_file = S.caseFile; }
    return b;
  }

  // ------------------------------------------------------------------ replies and the inputs
  // THE RULE: a reply from the server may write into the page state (answers patch, model,
  // notices, errors, S.check, the starting point, the result view) only if it was computed from
  // the inputs the page holds when it arrives.
  //  - S.rev counts local changes of the inputs (every answer, its origin, the name, "my mill",
  //    the starting point, the opened case file): touch() advances it, synchronously, at the
  //    change. Every request records the revision it was built from; accept() drops a reply from
  //    an older revision whole and sends a fresh check. Applying the patch of an accepted reply
  //    is not a local change (it does not invalidate the reply carrying it), but it advances the
  //    revision so that other replies, computed without it, are dropped.
  //  - S.ctx counts starting points (typical mill, worked example, case file, reopened run, new
  //    screening). A nozzle edit whose reply comes back after another answer changed is not
  //    lost: its nozzle marks are applied to the current answers (the same as the edit first,
  //    then that change) and a check follows; after a change of starting point it is dropped.
  //  - S.nav counts navigation (a run opened, back to the answers, new screening): replies that
  //    change the view or the result state are dropped once the person has moved on.
  // Nothing here depends on the debounce timer or on timing.
  function touch() { S.rev += 1; schedulePersist(); }
  var checkTimer = null;
  function scheduleCheck() {
    if (checkTimer) { clearTimeout(checkTimer); }
    checkTimer = setTimeout(timedCheck, 450);
    updateSide();
  }
  // a check due while a run is shown is held, not sent: the answers in the page are then not the
  // run's (a result opened by its address starts from a blank form), and the result does not
  // use the check; going back to the answers sends it (holdCheck, resumeCheck)
  function timedCheck() {
    if (S.view === 'run') { checkTimer = null; S.checkHeld = true; return; }
    runCheck().catch(pageFailed);
  }
  function holdCheck() { if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; S.checkHeld = true; } }
  function resumeCheck() { if (S.checkHeld) { S.checkHeld = false; scheduleCheck(); } }
  // the one gate for /api/case/check and /api/case/edit replies: true = apply it
  function accept(rev) { return rev === S.rev; }
  // SPEC28 4.5: on the set-up path the check waits until a product is chosen (the app would
  // refuse it for the product alone); the page shows the quiet "required" state it showed when
  // the refusal came back, and the first check goes when a product is chosen
  function checkHeld() { return isSetup() && !val('product'); }
  function runCheck() {
    if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; }
    if (checkHeld()) {
      takeCheck({status: 400, data: {error: {text: M.setup_words.product_required, question: 'product', step: 'rolling'}}});
      return Promise.resolve();
    }
    var rev = S.rev;
    return api('POST', '/api/case/check', body()).then(function (r) {
      if (!accept(rev)) { return runCheck(); }          // older inputs: dropped whole, check again
      takeCheck(r);
      // SPEC28 4.1: no answer: checked again when the app answers
      if (r.status === 0) { whenBack('check', function () { if (S.view === 'input') { scheduleCheck(); } else { S.checkHeld = true; } }); }
    });
  }
  function checkNow() { updateSide(); return runCheck(); }
  // the page is settled when the last reply applied was computed from the current inputs
  function settle() {
    return (S.editChain || Promise.resolve()).then(function () {
      return S.appliedRev === S.rev && !checkTimer ? null : runCheck().then(settle);
    });
  }
  var NOZZLE_KEYS = ['nozzle_levels', 'blocked_nozzles', 'coverage_blocked_nozzles'];
  // one nozzle edit: the server applies the rule and answers with the new answers and model;
  // edits are sent one after another, each from the answers the previous one left
  function sendEdit(edit, focusSel, after) {
    if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; }
    var ctx = S.ctx;
    S.editChain = (S.editChain || Promise.resolve()).then(function () {
      if (ctx !== S.ctx) { return null; }                 // starting point switched: dropped
      var rev = S.rev, b = body();
      b.edit = edit; S.busy = true; markBusy();
      return api('POST', '/api/case/edit', b).then(function (r) {
        S.busy = false; markBusy();
        if (ctx !== S.ctx) { return null; }               // starting point switched: dropped
        if (accept(rev)) {
          if (r.status === 200) { S.touched.nozzle_levels = true; S.focusSel = focusSel || null; }
          takeCheck(r);
          if (r.status === 200 && after) { after(); }
          return null;
        }
        // another answer changed while the edit was on its way: keep the edit (its nozzle
        // marks only), then check the current answers
        if (r.status === 200) {
          var p = r.data.answers_patch || {}, hit = false;
          NOZZLE_KEYS.forEach(function (k) { if (Object.prototype.hasOwnProperty.call(p, k)) { S.answers.values[k] = p[k]; hit = true; } });
          if (hit) { S.touched.nozzle_levels = true; touch(); }
        }
        return runCheck();
      });
    });
    S.editChain.catch(pageFailed);        // SPEC28 5.1: the chain's end (settle() waits on it too)
    return S.editChain;
  }
  function takeCheck(r) {
    S.errors = {}; S.generalError = null;
    // dependent answers the server reconciled (never silently): apply its patch, show notices.
    // A reset is held while a number is still being typed (an intermediate "5" of "53" mm must
    // not wipe the marks): the notice and the server's drawing show it, the answers keep the
    // marks, and leaving the field checks again (a run is refused while a reset is pending)
    var hold = !!S.typingField && ((r.data && r.data.reconciled) || []).some(function (n) { return n.kind === 'reset'; });
    S.heldReset = hold;
    var changed = hold ? applyReconciled({reconciled: r.data.reconciled}) : applyReconciled(r.data);
    if (changed) { touch(); }       // replies computed without this patch are now older
    S.appliedRev = S.rev;
    if (r.status === 200) {
      S.check = r.data; S.model = r.data.model; S.modelKey = r.data.model_key; S.modelStale = false;
    } else {
      S.check = null; S.modelStale = true;
      var e = (r.data && r.data.error) || {text: 'The inputs could not be checked.'};
      if (e.question) { S.errors[e.question] = e.text; } else { S.generalError = e.text; }
    }
    if (S.view === 'input') { if (changed) { render(); } else { refreshViews(); refreshNotices(); } }
    markErrors();
    updateSide();
  }
  function markBusy() {
    var n = app.querySelectorAll('[data-view="nozzles"]');
    for (var i = 0; i < n.length; i++) { n[i].classList.toggle('busy', S.busy); n[i].setAttribute('aria-busy', S.busy ? 'true' : 'false'); }
  }
  // redraw every part of the page that shows the drawing model whenever the model on screen
  // differs from the server's (the whole model, by its key), never on a hand-picked field
  function drawnState() { return modelKey() + (S.modelStale ? ':stale' : ''); }
  function refreshViews(force) {
    if (!force && S.drawnKey === drawnState()) { return; }
    // every view is redrawn; the focused field gets its focus back and keeps what the person is
    // still typing in it (sent when they leave the field)
    var act = document.activeElement, keep = null;
    if (act && act.id && app.contains(act) && act.closest('[data-view]')) {
      keep = {id: act.id, value: act.value, typing: act.tagName === 'INPUT' && act.type !== 'checkbox' && act.type !== 'radio'};
      try { keep.s = act.selectionStart; keep.e = act.selectionEnd; } catch (err) { keep.s = null; }
    }
    var nodes = app.querySelectorAll('[data-view]');
    for (var i = 0; i < nodes.length; i++) {
      var name = nodes[i].getAttribute('data-view');
      nodes[i].innerHTML = name.indexOf('addon:') === 0 ? addonStatusHtml(name.slice(6)) : name.indexOf('addonclear:') === 0 ? addonClearHtml(name.slice(11)) : name.indexOf('routepass:') === 0 ? routePassHtml(Number(name.slice(10))) : name === 'addoncount' ? addonCountHtml() : VIEWS[name]();
    }
    S.drawnKey = drawnState();
    ecSweep();                            // SPEC28 package 10: charts whose box was drawn again
    if (keep) {
      var n = document.getElementById(keep.id);
      if (n) {
        if (keep.typing && n.value !== keep.value) { n.value = keep.value; }
        n.focus({preventScroll: true});
        try { if (keep.s !== null && keep.s !== undefined) { n.setSelectionRange(keep.s, keep.e); } } catch (err) { /* number fields */ }
      }
    }
    restoreFocus();
    markBusy();
  }
  function restoreFocus() {
    if (!S.focusSel) { return; }
    var f = app.querySelector(S.focusSel); S.focusSel = null;
    if (f) { f.focus({preventScroll: true}); }
  }
  // notices of the last check, under their question (refreshed with every check)
  function noticeHtml(qid) {
    var n = S.notices && S.notices[qid];
    if (!n) { return ''; }
    return '<div class="notice ' + n.kind + '" role="status">' + esc(n.text) +
      (n.kind === 'reset' && S.heldReset ? ' (Not applied while you are still typing: it applies when you leave the field.)' : '') + '</div>';
  }
  function refreshNotices() {
    var slots = app.querySelectorAll('[data-notice]');
    for (var i = 0; i < slots.length; i++) { slots[i].innerHTML = noticeHtml(slots[i].getAttribute('data-notice')); }
  }
  function staleNote() {
    return staleShown() ? '<p class="stale-note" role="status">Not updated: an answer is not accepted (marked in red). This shows the last accepted inputs.</p>' : '';
  }
  function applyReconciled(data) {
    var notes = (data && data.reconciled) || [], patch = (data && data.answers_patch) || {};
    S.notices = {};
    notes.forEach(function (n) { S.notices[n.question] = {text: n.text, kind: n.kind}; });
    var changed = false;
    Object.keys(patch).forEach(function (q) {
      if (!Q[q]) { return; }
      if (!same(S.answers.values[q], patch[q])) { S.answers.values[q] = patch[q]; changed = true; }
      // SPEC27 package 7: the product gauge filled in from the product (or taken back)
      if (q === 'doubled') { S.answers.origins[q] = patch[q] === true ? 'gauge' : 'preset'; }
      if (q === 'recipe_product_gauge') { if (patch[q] === null) { delete S.answers.origins[q]; } else { S.answers.origins[q] = 'product'; } }
    });
    return changed;
  }
  // review round 2: the set-up path's one required answer (the product) left empty reads as a
  // required answer, not as a mistake, until the person first tries to run; after that attempt
  // it is marked in red as any other answer
  function quietErr(id) { return isSetup() && id === 'product' && !val('product') && !S.runTried; }
  function shownErr(id) { return quietErr(id) ? '' : (S.errors[id] || ''); }
  function shownErrIds() { return Object.keys(S.errors).filter(function (k) { return !quietErr(k); }); }
  // the drawing kept from before an answer that is not accepted: not said for a quiet one
  function staleShown() { return S.modelStale && (!!S.generalError || shownErrIds().length > 0 || !Object.keys(S.errors).length); }
  function markErrors() {
    var nodes = app.querySelectorAll('.q');
    for (var i = 0; i < nodes.length; i++) {
      var id = nodes[i].getAttribute('data-q');
      var bad = shownErr(id);
      nodes[i].classList.toggle('bad', !!bad);
      var slot = nodes[i].querySelector('.err');
      if (slot) { slot.textContent = bad || ''; }
    }
  }
  // ------------------------------------------------------------------ question widgets
  // ctx: {get(id), prefix} lets the same widgets edit the form answers or pending changes
  var FORM = {get: val, prefix: 'f', origin: true};
  // the route on the set-up path: the same question with the set-up path's help (SPEC24 p. 10)
  var SETUP_FORM = {get: val, prefix: 'f', origin: true, help: {route: function () { return M.setup_words.route_help; }},
    wording: {route: function () { return isPropose() ? M.recipe_route_wording : M.setup_words.route_wording; }}};

  function unitText(q) { return q.unit_label ? '<span class="unit">' + esc(q.unit_label) + '</span>' : ''; }
  function fmtVal(q, v) {
    if (v === null || v === undefined) { return 'not set'; }
    if (q.kind === 'yesno') { return v ? 'yes' : 'no'; }
    if (q.kind === 'ticks' && Array.isArray(v)) {
      return q.choices.filter(function (c) { return v.indexOf(c.value) >= 0; }).map(function (c) { return c.label; }).join('; ');
    }
    if (q.kind === 'choice') {
      for (var i = 0; i < q.choices.length; i++) { if (q.choices[i].value === v) { return q.choices[i].label; } }
    }
    if (Array.isArray(v)) { return v.length + ' entr' + (v.length === 1 ? 'y' : 'ies'); }
    if (typeof v === 'number') { return sig(v, 4) + (q.unit_label ? ' ' + q.unit_label : ''); }
    return String(v);
  }

  // interface review package 4 (finding 6): where a value comes from is one small control at
  // the right of the unit, in place of three radios. It reads "typical" while the value is the
  // starting point's, "estimated" once it is edited; one press marks it "measured", the next
  // press takes that back. The stored origins are the same three ('preset', 'estimated',
  // 'measured'); "Use the typical value" (on the typical-value line) sets a value back.
  var PROV_WORD = {preset: 'typical', estimated: 'estimated', measured: 'measured'};
  function provOf(id) { var o = S.answers.origins[id]; return PROV_WORD[o] ? o : 'preset'; }
  function provLabel(o) { return 'Where this value comes from: ' + PROV_WORD[o] + (o === 'measured' ? '. Press to take back "measured".' : '. Press to mark it as measured.'); }
  function provHtml(q, ctx) {
    if (!q.origin_tracked || !ctx.origin) { return ''; }
    var o = provOf(q.id);
    return '<button type="button" class="prov p-' + o + '" data-prov="' + q.id + '" aria-label="' + esc(provLabel(o)) + '" title="' + esc(provLabel(o)) + '">' + PROV_WORD[o] + '</button>';
  }
  // the control follows a typed value at once (package 1, bug 1: never a stale state)
  function paintProv(id) {
    var o = provOf(id);
    app.querySelectorAll('[data-prov="' + id + '"]').forEach(function (b) {
      b.className = 'prov p-' + o; b.textContent = PROV_WORD[o];
      b.setAttribute('aria-label', provLabel(o)); b.setAttribute('title', provLabel(o));
    });
  }
  // package 5: the "Typical value: ... · Use the typical value" line follows a typed value at
  // once (it appears as soon as the value differs from the typical one, and goes when it is
  // the same again), without drawing the step again
  function paintTypical(id) {
    var q = Q[id];
    app.querySelectorAll('[data-tyslot="' + id + '"]').forEach(function (n) {
      var h = typicalLine(q, FORM); if (n.innerHTML !== h) { n.innerHTML = h; }
    });
  }
  // one line per step says what the control is, before the first one
  function provHelp(q, ctx) {
    ctx = ctx || FORM;
    if (!q.origin_tracked || !ctx.origin || ctx.prefix !== 'f' || S.provSaid) { return ''; }
    S.provSaid = true;
    return '<p class="provhelp small soft">The small mark at the right of a value says where it comes from: "typical" until you change the value, then "estimated". Press it to mark a value as measured; press again to take that back.</p>';
  }
  // finding 6: fields that pair naturally sit two across on a wide screen (entry beside exit,
  // unwind beside rewind, the smallest beside the largest); one across on a phone
  var PAIRS = {ml_max_entry_gauge: 'ml_min_exit_gauge', valve_min_on: 'valve_min_off'};
  function partnerOf(id) {
    if (PAIRS[id]) { return PAIRS[id]; }
    var m = /(^|_)entry(_|$)/.exec(id);
    return m ? id.slice(0, m.index) + m[1] + 'exit' + m[2] + id.slice(m.index + m[0].length) : null;
  }
  // the questions of a list rendered, pairs side by side; sub = {question id: sub-heading}
  function qsHtml(qs, sub, ctx) {
    sub = sub || {};
    var ids = qs.map(function (q) { return q.id; }), used = {}, h = '', heads = null;
    qs.forEach(function (q) {
      if (used[q.id]) { return; }
      var pid = partnerOf(q.id), k = pid ? ids.indexOf(pid) : -1, p = k >= 0 ? qs[k] : null;
      if (p && !used[p.id] && q.kind === 'number' && p.kind === 'number') {
        used[q.id] = used[p.id] = true;
        if (sub[q.id] && sub[p.id]) { heads = [sub[q.id], sub[p.id]]; h += '<div class="qpair qhead"><p class="subhead">' + esc(sub[q.id]) + '</p><p class="subhead">' + esc(sub[p.id]) + '</p></div>'; }
        else if (sub[q.id]) { heads = null; h += '<p class="subhead">' + esc(sub[q.id]) + '</p>'; }
        // package 5: under the column heads ("Unwind reel", "Rewind reel") a label does not
        // repeat its head on a wide screen; the full label stays its accessible name and shows
        // on a phone, where the heads are not shown
        h += (provHelp(q, ctx) || provHelp(p, ctx)) + '<div class="qpair">' + renderQ(q, ctx, heads && heads[0]) + renderQ(p, ctx, heads && heads[1]) + '</div>';
        return;
      }
      used[q.id] = true;
      if (sub[q.id]) { heads = null; }
      h += (sub[q.id] ? '<p class="subhead">' + esc(sub[q.id]) + '</p>' : '') + renderQ(q, ctx);
    });
    return h;
  }
  // "More details": one closed fold per sub-group, its line saying its state
  function changedQ(q) {
    var v = val(q.id);
    if (q.unknown === 'preset') { return !same(v, pv(q.id)); }
    return !(v === null || v === undefined || (Array.isArray(v) && !v.length));
  }
  function groupStateHtml(ids) {
    var qs = ids.map(function (id) { return Q[id]; }).filter(Boolean), n = qs.length;
    var c = qs.filter(changedQ).length, typ = qs.every(function (q) { return q.unknown === 'preset'; });
    var t = c ? c + ' of ' + n + ' changed' : n + ' value' + (n === 1 ? '' : 's') + (typ ? (n === 1 ? ', typical' : ', all typical') : ', none given');
    return '<span class="g-state ' + (c ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (c ? '●' : '○') + '</span> ' + t + '</span>';
  }
  function moreGroups(key, rest) {
    S.grpQs = S.grpQs || {};
    return '<h3 class="morehead">More details <span class="small soft">(' + rest.length + ' more values)</span></h3>' + groupBy(rest).map(function (g) {
      var k = key + ':' + g.group, open = S.openMore && S.openMore[k];
      S.grpQs[k] = g.qs.map(function (q) { return q.id; });
      return '<details class="addons setup-fold moregrp" data-more="' + esc(k) + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.group === 'More details' ? 'Other values' : g.group) +
        '</span> <span data-grpstate="' + esc(k) + '">' + groupStateHtml(S.grpQs[k]) + '</span></summary>' + qsHtml(g.qs) + '</details>';
    }).join('');
  }
  function paintGroupStates() {
    app.querySelectorAll('[data-grpstate]').forEach(function (n) {
      var ids = (S.grpQs || {})[n.getAttribute('data-grpstate')];
      if (ids) { var h = groupStateHtml(ids); if (n.innerHTML !== h) { n.innerHTML = h; } }
    });
  }

  // SPEC26 3.2: the pass's friction is backed out of its route pass's logged force
  function passFricHtml() {
    var t = (model().route || {}).pass_friction_from_row;
    return t ? '<div class="typical"><span class="badge fromforce">from the logged force</span> ' + esc(t) + '</div>' : '';
  }
  // which of the two stiffnesses of the stand the check used where the person gave the other
  function standLineHtml(k) {
    var t = (model().stand || {})[k];
    return t ? '<div class="typical">' + esc(t) + '</div>' : '';
  }
  function typicalLine(q, ctx) {
    var tf = typicalFillLine(q, ctx);              // SPEC29 package 19: filled from a typical header
    if (!q.origin_tracked || !ctx.origin) { return tf; }
    // the friction of the pass: a view of the drawing model, redrawn with every check
    var pf = q.id === 'friction' && ctx.prefix === 'f' ? '<div data-view="passfric">' + passFricHtml() + '</div>' : '';
    if (pf && (model().route || {}).pass_friction_from_row) { return pf; }
    var p = pv(q.id), out = '';
    var pe = q.id === 'flow_stress' && ctx.prefix === 'f' ? '<div data-view="passest">' + passEstHtml() + '</div>' : '';
    if (pe && passEstHtml()) { return pe; }
    if (p !== null && !same(p, ctx.get(q.id))) {
      // review of SPEC29 package 19: beside a value from a typical header the starting point's
      // value is named so that the two cannot be mistaken for one another
      var th = !!tf;
      out = (th ? 'The app\'s own default: ' : 'Typical value: ') + esc(fmtVal(q, p)) + '. ' + (ctx.prefix === 'f' ? '<button type="button" class="btn link provreset" data-prov-reset="' + q.id + '">' + (th ? 'Use it instead' : 'Use the typical value') + '</button> ' : '');
    }
    if (S.suggested[q.id] || ((q.id === 'alloy' || q.id === 'temper') && S.answers.values.alloy_stated === false)) {
      out += '<span class="badge suggest">suggested — confirm</span> ' +
        'Typical value from the literature for this product and gauge. Change it or mark it to confirm it.';
    }
    var st = ctx.prefix !== 'f' ? '' : q.id === 'stretch_modulus' ? '<div data-view="standmod">' + standLineHtml('modulus_line') + '</div>' :
      q.id === 'mill_modulus' ? '<div data-view="standhouse">' + standLineHtml('housing_line') + '</div>' : '';
    return (out ? '<div class="typical">' + out + '</div>' : '') + pf + pe + tf + st;
  }
  // SPEC26 review: the pass's flow stress is the route's estimated figure (taken by "Study this
  // pass", or the pass is its estimated route row in the built case), marked as on the route row
  function passEstHtml() {
    var f = S.answers.pass_flow_stress_estimated;
    var on = f === true || (f !== false && (model().route || {}).pass_estimated);
    return on ? '<div class="typical pestim"><span class="badge est">estimated</span> ' + esc(M.pass_estimate_words) + '</div>' : '';
  }

  function chipGroup(q, ctx, choices, current, unknownLabel) {
    var name = ctx.prefix + '-' + q.id;
    var h = '<fieldset class="chips"><legend class="sr">' + esc(qWord(q)) + '</legend>';
    choices.forEach(function (c, i) {
      h += '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-' + i +
        '" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(c.value)) + '"' +
        (same(current, c.value) ? ' checked' : '') + '>' + esc(c.label) + '</label>';
    });
    if (unknownLabel) {
      h += '<label class="chip unknown"><input type="radio" name="' + name + '" id="' + name +
        '-u" data-chip="' + q.id + '" data-v="null"' + (current === null ? ' checked' : '') + '>' +
        esc(unknownLabel) + '</label>';
    }
    return h + '</fieldset>';
  }

  // issue 95: a question where several answers may be ticked (one checkbox each; nothing
  // ticked is "Don't know"); "Nothing I know of" stands alone (07_events.js)
  function tickGroup(q, ctx, current) {
    var name = ctx.prefix + '-' + q.id, cur = Array.isArray(current) ? current : [];
    return '<fieldset class="chips ticks"><legend class="sr">' + esc(qWord(q)) + '</legend>' + q.choices.map(function (c, i) {
      return '<label class="chip"><input type="checkbox" name="' + name + '" id="' + name + '-' + i + '" data-tick="' + q.id + '" data-v="' + esc(c.value) + '"' +
        (cur.indexOf(c.value) >= 0 ? ' checked' : '') + '>' + esc(c.label) + '</label>';
    }).join('') + '</fieldset><p class="small soft tickhint">Tick all that apply. Nothing ticked counts as "Don\'t know".</p>';
  }

  function widget(q, ctx) {
    var v = ctx.get(q.id), id = ctx.prefix + '-in-' + q.id;
    var unk = q.unknown === 'preset' ? null : "Don't know / not checked";
    // nozzle marks: views of the drawing model (one stored answer, see apply_nozzle_edit)
    if (q.id === 'blocked_nozzles' && ctx.prefix === 'f') { return '<div data-view="blocked">' + blockedView() + '</div>'; }
    if (q.id === 'thickness_class' && ctx.prefix === 'f') { return '<div data-view="tclass">' + VIEWS.tclass() + '</div>'; }
    if (q.id === 'coverage_blocked_nozzles' && ctx.prefix === 'f' && coverageView() !== null) { return '<div data-view="coverage">' + coverageView() + '</div>'; }
    var note = q.id === 'coverage_blocked_nozzles' && ctx.prefix === 'f' ? '<div data-view="covnote">' + coverageNote() + '</div>' : '';
    if (q.kind === 'yesno') {
      return chipGroup(q, ctx, [{value: true, label: 'Yes'}, {value: false, label: 'No'}], v, unk);
    }
    if (q.kind === 'ticks') { return tickGroup(q, ctx, v); }
    if (q.id === 'ac_passes' && Array.isArray(v) && ctx.prefix === 'f') { return passesChoice(q); }
    if (q.kind === 'choice') {
      if (q.choices.length <= 6 && q.unknown !== 'preset') {
        return chipGroup(q, ctx, q.choices, v, unk);
      }
      var h = '<select id="' + id + '" data-select="' + q.id + '">';
      if (q.unknown !== 'preset' || v === null) { h += '<option value="null">' + (q.id === 'product' ? 'Not chosen' : "Don't know") + '</option>'; }
      q.choices.forEach(function (c) {
        h += '<option value="' + esc(JSON.stringify(c.value)) + '"' + (same(c.value, v) ? ' selected' : '') + '>' + esc(c.label) + '</option>';
      });
      return h + '</select>';
    }
    if (q.kind === 'number') {
      return '<div class="numrow"><input type="number" step="any" inputmode="decimal" id="' + id +
        '" data-num="' + q.id + '" value="' + (isNum(v) ? esc(v) : '') + '" placeholder="' +
        (q.unknown === 'preset' ? 'typical value' : "Don't know") + '" aria-describedby="' + ctx.prefix +
        '-h-' + q.id + '">' + unitText(q) + provHtml(q, ctx) + '</div>';
    }
    if (q.kind === 'text') {
      return '<div class="numrow"><input type="text" class="wide" id="' + id + '" data-text="' + q.id +
        '" value="' + esc(v === null ? '' : v) + '" aria-describedby="' + ctx.prefix + '-h-' + q.id + '"></div>';
    }
    if (q.kind === 'numbers') {
      return note + '<div class="numrow"><input type="text" class="wide" id="' + id + '" data-nums="' + q.id +
        '" value="' + esc(Array.isArray(v) ? v.join(', ') : '') + '" placeholder="' +
        (q.unknown === 'preset' ? 'none' : "Don't know") + '" aria-describedby="' + ctx.prefix + '-h-' + q.id +
        '">' + unitText(q) + '<span class="small soft">separate with commas</span></div>';
    }
    if (q.id === 'bp_waits' && ctx.prefix === 'f') { return '<div data-view="bpwaits">' + VIEWS.bpwaits() + '</div>'; }   // SPEC30 package 11
    if (q.kind === 'list') { return listEditor(q, ctx) + (q.id === 'spray_rows' && ctx.prefix === 'f' ? '<div data-view="rows">' + VIEWS.rows() + '</div>' : ''); }
    if (q.kind === 'positions') { return bandsInput(q, ctx); }
    if (q.kind === 'nozzles') { return nozzleInput(q, ctx); }
    return '';
  }

  // SPEC26 package 3: a field's hint (band_plain) as its label's tooltip (the first sentence) and,
  // for the route, all of them in one fold under the table
  function firstSentence(t) { var m = /^(.*?[.;:])(\s|$)/.exec(t || ''); return m ? m[1].replace(/[;:]$/, '.') : (t || ''); }
  // issue 95 (rank 8): a column of a list in the words of the kind of fault chosen
  function qFields(q) {
    var kw = kindWords(q), own = kw && kw.fields;
    return !own ? q.fields : q.fields.map(function (f) { return own[f.name] ? Object.assign({}, f, {label: own[f.name]}) : f; });
  }
  function fieldLabel(f) {
    var lab = esc(f.label) + (f.unit_label ? ' (' + esc(f.unit_label) + ')' : '');
    return f.hint ? '<span class="mark flabt" tabindex="0" data-tip="' + esc(firstSentence(f.hint)) + '" title="' + esc(firstSentence(f.hint)) + '">' + lab + '</span>' : lab;
  }
  function listEditor(q, ctx) {
    var rows = Array.isArray(ctx.get(q.id)) ? ctx.get(q.id) : [];
    var route = q.id === 'route' && ctx.prefix === 'f', est = route ? routeEstimate() : null;
    // interface review A3: an empty list is only "Add ..." and its one-line hint
    var add = '<button type="button" class="btn" data-list-add="' + q.id + '">Add ' + (q.id === 'route' ? 'a pass' : q.id === 'pitch_observations' ? 'a measurement' : 'an entry') + '</button>';
    if (!rows.length) { return add + ' <span class="small soft">Nothing entered: counts as "Don\'t know".</span>'; }
    // A5: on a wide screen the route's pass name has a line of its own above the row's numbers
    // SPEC29 package 19: the rows of the spray header (nine fields with the blocks) as one block
    // per row on every width, so no column hides at the side
    var h = '<div class="scrollbox"><table class="listedit' + (route ? ' routeedit' : '') + (q.id === 'spray_rows' || q.id === 'idle_rolls' ? ' rowsedit' : '') + '"' + (route ? ' style="--nf:' + (q.fields.length - 1) + '"' : '') + '><thead><tr>';
    var fields = qFields(q);
    fields.forEach(function (f) { h += '<th scope="col">' + fieldLabel(f) + '</th>'; });
    if (q.id === 'route') { h += '<th scope="col">' + (isSetup() ? 'Under study' : 'Bands show') + '</th>'; }
    h += '<th scope="col"><span class="sr">Remove</span></th></tr></thead><tbody>';
    rows.forEach(function (row, i) {
      h += '<tr>';
      fields.forEach(function (f, k) {
        var v = row[f.name], a = ' data-list="' + q.id + '" data-row="' + i + '" data-field="' + f.name + '"';
        // the field's label for the phone layout (one block per entry, labelled fields)
        var tdo = f.hint ? '<td class="' + (k === 0 && f.kind === 'text' ? 'lname' : 'lf') + '"><span class="flab">' + fieldLabel(f) + '</span>' :
          '<td class="' + (k === 0 && f.kind === 'text' ? 'lname' : 'lf') + '" data-label="' + esc(f.label + (f.unit_label ? ' (' + f.unit_label + ')' : '')) + '">';
        var lab = ' aria-label="' + esc(f.label + ', entry ' + (i + 1)) + '"';
        if (q.id === 'idle_rolls' && f.name === 'wall_m' && row.form !== 'tube') {
          // SPEC30 package 11: the wall is asked for a tube only
          h += tdo + '<span class="soft nowall">tube only</span></td>';
        } else if (f.kind === 'choice') {
          // an optional choice starts at "Don't know" (SPEC30 package 11: the construction)
          h += tdo + '<select' + a + lab + '>' + (f.optional ? '<option value=""' + (v === null || v === undefined ? ' selected' : '') + '>Don\'t know</option>' : '') + f.choices.map(function (c) {
            return '<option value="' + esc(c.value) + '"' + (c.value === v ? ' selected' : '') + '>' + esc(c.label) + '</option>';
          }).join('') + '</select></td>';
        } else if (f.kind === 'numbers') {
          h += tdo + '<input type="text"' + a + lab + ' data-fkind="numbers" value="' + esc(Array.isArray(v) ? v.join(', ') : '') + '"></td>';
        } else if (f.kind === 'text') {
          h += tdo + '<input type="text"' + a + lab + ' data-fkind="text" value="' + esc(v === null || v === undefined ? '' : v) + '"></td>';
        } else if (route && f.name === 'mean_flow_stress_pa') {
          // the estimate action (SPEC26 A3 (d)): offered on a row without a flow stress when a
          // product is chosen; a value it filled shows "estimated" until the person types one
          h += tdo + '<input type="number" step="any"' + a + lab + ' data-fkind="number" value="' + (isNum(v) ? esc(v) : '') + '">' +
            (row.mean_flow_stress_estimated && isNum(v) ? '<span class="badge est">estimated</span>' : '') +
            (!isNum(v) && est ? '<button type="button" class="btn link estact" data-est-row="' + i + '">' + esc(est.action) + '</button>' : '') + '</td>';
        } else {
          h += tdo + '<input type="number" step="any"' + a + lab + ' data-fkind="number" value="' + (isNum(v) ? esc(v) : '') + '"></td>';
        }
      });
      if (q.id === 'route') {
        h += '<td class="lact"><span data-view="routepass:' + i + '">' + routePassHtml(i) + '</span></td>';
      }
      h += '<td class="ldel"><button type="button" class="btn" data-list-del="' + q.id + '" data-row="' + i + '" aria-label="Remove entry ' + (i + 1) + '" title="Remove"><span aria-hidden="true">✕</span><span class="rmw" aria-hidden="true"> Remove</span></button></td></tr>';
    });
    h += '</tbody></table></div>' + add;
    if (route) { h += '<div data-view="routeest">' + routeEstimateHtml() + '</div>' + routeHints(q); }
    return h;
  }
  // under the route: the estimated figure with its origin and what it costs, and the action for
  // every pass without a flow stress; without a product, why it is not offered
  // the figure of the product chosen now (sent once with the page, band_plain.route_estimate)
  function routeEstimate() { var pid = val('product'); return pid && M.route_estimates ? M.route_estimates[pid] || null : null; }
  function routeEstimateHtml() {
    var r = {estimate: routeEstimate(), estimate_no_product: M.route_estimate_no_product}, rows = Array.isArray(val('route')) ? val('route') : [];
    var empty = rows.filter(function (x) { return !isNum(x.mean_flow_stress_pa); }).length;
    var marked = rows.filter(function (x) { return x.mean_flow_stress_estimated && isNum(x.mean_flow_stress_pa); }).length;
    if (!rows.length || (!empty && !marked)) { return ''; }
    if (!r.estimate) { return '<p class="small soft estnote">' + esc(r.estimate_no_product) + '</p>'; }
    return '<div class="estbox"><p class="small"><strong>' + esc(r.estimate.words) + '</strong> ' + esc(r.estimate.cost) + '</p>' +
      (empty ? '<p><button type="button" class="btn" data-est-all="1">' + esc(r.estimate.all_action) + ' (' + empty + ')</button></p>' : '') +
      '<details class="small"><summary>Where the figure comes from</summary><p>' + esc(r.estimate.basis) + '</p></details></div>';
  }
  function routeHints(q) {
    return '<details class="more colhints" data-more="routehints"' + (S.openMore && S.openMore.routehints ? ' open' : '') + '><summary>What each column means</summary><dl>' +
      q.fields.filter(function (f) { return f.hint; }).map(function (f) {
        return '<dt>' + esc(f.label) + (f.unit_label ? ' (' + esc(f.unit_label) + ')' : '') + '</dt><dd>' + esc(f.hint) + '</dd>';
      }).join('') + '</dl><p class="small soft">No hint fills in a value.</p></details>';
  }

  function renderQ(q, ctx, head) {
    ctx = ctx || FORM;
    var word = ctx.wording && ctx.wording[q.id] ? ctx.wording[q.id]() : qWord(q), wh = esc(word);
    var hb = head ? head.replace(/\s*\([^)]*\)\s*$/, '') : '';           // "Unwind reel (entry strip)" -> "Unwind reel"
    if (hb && word.indexOf(hb + ': ') === 0) { wh = '<span class="qpre">' + esc(hb + ': ') + '</span><span class="qrest">' + esc(word.slice(hb.length + 2)) + '</span>'; }
    return provHelp(q, ctx) + '<div class="q" id="' + ctx.prefix + '-q-' + q.id + '" data-q="' + q.id + '">' +
      '<label class="w" for="' + ctx.prefix + '-in-' + q.id + '">' + wh + '</label>' +
      (ctx.help && ctx.help[q.id] ? helpHtml(q, ctx.prefix, ctx.help[q.id](), '') : helpHtml(q, ctx.prefix, qHelp(q), qMore(q))) +
      (ctx.prefix === 'f' ? '<div class="notice-slot" data-notice="' + q.id + '">' + noticeHtml(q.id) + '</div>' : '') +
      (q.kind === 'list' && Array.isArray(ctx.get(q.id)) && ctx.get(q.id).length && provHtml(q, ctx) ? '<div class="provrow">' + provHtml(q, ctx) + '</div>' : '') +
      widget(q, ctx) + (q.kind === 'number' || q.kind === 'list' || !provHtml(q, ctx) ? '' : '<div class="provrow">' + provHtml(q, ctx) + '</div>') + (ctx.prefix === 'f' ? '<div class="tyslot" data-tyslot="' + q.id + '">' + typicalLine(q, ctx) + '</div>' : typicalLine(q, ctx)) +
      (q.id === 'ac_coil_mass' && ctx.prefix === 'f' ? '<div data-view="packshare">' + VIEWS.packshare() + '</div>' : '') +   // SPEC30 package 11
      '<div class="err" role="alert">' + esc(shownErr(q.id)) + '</div></div>';
  }

  function parseNums(text) {
    var t = String(text).trim();
    if (!t) { return null; }
    var parts = t.split(/[,;\s]+/).filter(Boolean).map(Number);
    return parts.every(isFinite) ? parts : undefined;
  }
  // ------------------------------------------------------------------ the strip drawing
  // One drawing for input (place bands, mark nozzles) and for the result (what fits where).
  var W = 1000, ML = 14, MR = 14;
  // drawings are laid out at about their on-screen width, so 12 px text stays 12 px
  // package 5: a drawing (an input drawing, a chart of a result card) is drawn again at the width
  // it is shown at when it is shown narrower than drawn (the column beside the side panel, a
  // fold, a card inside a card), so its text is its size on the screen
  function drawW(key) { var f = key && S.dwFix && S.dwFix[key]; return f || drawW0(); }
  function fitDrawings() {
    var again = false;
    app.querySelectorAll('svg[data-dwkey]').forEach(function (sv) {
      var k = sv.getAttribute('data-dwkey'), want = Number(sv.getAttribute('data-dw')), got = Math.round(sv.getBoundingClientRect().width);
      if (got > 200 && (want - got) / want > 0.01) { S.dwFix = S.dwFix || {}; if (S.dwFix[k] !== got) { S.dwFix[k] = got; again = true; } }
    });
    return again;
  }
  function dwAttr(key, w) { return key ? ' data-dwkey="' + key + '" data-dw="' + Math.round(w) + '"' : ''; }
  function drawW0() { return window.innerWidth < 860 ? Math.max(300, window.innerWidth - 70) :  Math.round(Math.max(320, Math.min(1112, (app.clientWidth || window.innerWidth) - (window.innerWidth < 860 ? 70 : 120)))); }
  var KIND_STYLE = {   // dash pattern + letter: never colour alone
    steady_stripes: {dash: '', letter: 'S', colour: 'var(--orange)'},
    blocked_or_low_level_nozzles: {dash: '6 3', letter: 'N', colour: 'var(--blue)'},
    event_nozzles: {dash: '2 3', letter: 'V', colour: 'var(--blue)'},
    event_stripe_peaks: {dash: '8 3 2 3', letter: 'E', colour: 'var(--orange)'},
    incoming_ridges: {dash: '10 4', letter: 'R', colour: 'var(--soft)'},
    two_tone: {dash: '1 2', letter: 'T', colour: 'var(--soft)'}
  };

  var LETTER_ROWS = 4, LETTER_STEP = 15;   // at most four candidate letters stacked over one place

  function drawStrip(o) {
    W = o.compact ? Math.max(320, Math.round(drawW() / 2 - 30)) : drawW(o.id);
    var barrel = o.barrel || (o.edge * 2 + o.width) || 1.5;
    var sx = (W - ML - MR) / barrel;
    function X(m) { return ML + m * sx; }
    var res = o.result, hasTh = res && res.thermal_profile;
    // the caption under the top label says what the view is (wrapped to the drawing width)
    // SPEC29 package 19: the spacing label reads the blocks of the header ("18 at 26 mm, 22 at
    // 35 mm"), first in the caption, wrapped with it to the drawing width
    var cap = wrapWords((o.spacing ? 'Nozzle ' + o.spacing + '. ' : '') + captionOf(o.rows), Math.max(30, Math.floor((W - ML - MR) / 6.6)));
    // SPEC30 package 12: a header fed from one end gets an arrow at the fed nozzle(s) and short
    // words ("fed here; far end −6.8 %") in a line of its own above the nozzles
    var fd = o.feed || null;
    var off = 15 * cap.length + (fd ? 18 : 0), narrow = W < 600;
    // nozzle row, then the work roll (the fans end on it), then the strip under it
    // candidate letters (result) stack in up to LETTER_ROWS rows over close marks; lay them out
    // first, so the strip moves down by the rows actually used and no letter sits on the roll bar
    // package 5 (A9): rows 15 units apart so stacked letters never touch; on a phone at most two
    // fixed rows; a letter already shown at the same place is not repeated (its box keeps its
    // dash pattern, its tooltip says the letter, the legend explains it); a letter with no free
    // row at its place is left out the same way, never drawn over another
    var letters = [], rowsUsed = 0, maxRows = narrow ? 2 : LETTER_ROWS;
    if (res && res.predicted) {
      res.predicted.forEach(function (p) {
        var lt = (KIND_STYLE[p.kind] || {letter: '?'}).letter;
        p.positions_m.forEach(function (x) {
          var lx = X(x), row = 0;
          if (letters.some(function (q) { return !q.skip && q.l === lt && Math.abs(q.x - lx) < 11; })) { letters.push({x: lx, r: 0, l: lt, skip: true}); return; }
          var taken = function (rw) { return letters.some(function (q) { return !q.skip && q.r === rw && Math.abs(q.x - lx) < 11; }); };
          while (row < maxRows - 1 && taken(row)) { row += 1; }
          // every row taken at this place: the letter is left out rather than drawn over another
          if (taken(row)) { letters.push({x: lx, r: 0, l: lt, skip: true}); return; }
          letters.push({x: lx, r: row, l: lt});
          rowsUsed = Math.max(rowsUsed, row + 1);
        });
      });
    }
    var yN = 38 + off, yRoll = (hasTh ? 146 : 92) + off, RH = 14;
    var yTop = yRoll + RH + 20 + LETTER_STEP * Math.max(0, rowsUsed - 1), yBot = yTop + 84, yRul = yBot + 8, H = yRul + 44 + (narrow ? 16 : 0);
    var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="group" aria-label="' + esc(o.label) + '"' +
      (o.id ? ' id="' + o.id + '"' + dwAttr(o.id, W) : '') + ' data-barrel="' + barrel + '" data-edge="' + o.edge +
      '" data-width="' + o.width + '" data-ml="' + ML + '" data-sx="' + sx + '">';
    s += '<defs><pattern id="half" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="var(--card)"/>' +
      '<path d="M0 4L4 0" stroke="var(--ink)" stroke-width="1.4"/></pattern>' +
      '<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<rect width="2" height="6" fill="var(--soft)"/></pattern></defs>';
    // top label and caption, then the work roll as one thin bar of barrel length
    s += '<text x="' + X(0) + '" y="13" font-size="12" class="softtext">Coolant nozzles, numbered from nozzle 1</text>';
    cap.forEach(function (line, k) {
      s += '<text x="' + X(0) + '" y="' + (28 + 15 * k) + '" font-size="12" class="softtext drawcap">' + esc(line) + '</text>';
    });
    s += '<rect class="workroll" x="' + X(0) + '" y="' + yRoll + '" width="' + (barrel * sx) + '" height="' + RH + '" rx="3"/>';
    s += '<text x="' + (X(0) + 6) + '" y="' + (yRoll + 11) + '" font-size="12" class="softtext" style="pointer-events:none">work roll, barrel ' + mmInt(barrel) + '</text>';
    var noz = o.nozzles || [];
    // interface review E1: an input drawing is ONE tab stop (a roving tab stop over its nozzles
    // and bands, in their order across the strip); arrow keys move inside, Escape leaves
    var inter = !!o.interactive, rvItems = [];
    if (inter) {
      noz.forEach(function (n) { rvItems.push({k: 'n' + n.index, x: n.pos}); });
      (o.bands || []).forEach(function (b, i) { rvItems.push({k: 'b' + i, x: b.x}); });
      if (fd) { rvItems.push({k: 'f', x: fd.at_m[0]}); }
      rvItems.sort(function (a, b) { return a.x - b.x; });
    }
    var rvOn = inter && rvItems.length ? (S.rv && S.rv[o.id] && rvItems.some(function (it) { return it.k === S.rv[o.id]; }) ? S.rv[o.id] : rvItems[0].k) : null;
    function rvAttr(k, x) { return ' tabindex="' + (k === rvOn ? '0' : '-1') + '" data-rvk="' + k + '" data-x="' + x.toFixed(1) + '"'; }
    var pitch = noz.length > 1 ? (noz[1].pos - noz[0].pos) * sx : 30;
    var r = Math.max(4, Math.min(10, pitch * 0.32));
    // the spray valves of the flatness control (the engine's grouping), as brackets
    (o.valves || []).forEach(function (v) {
      var xa = X(v.start_m) - r, xb = X(v.end_m) + r, yv = yN - r - 5;
      s += '<path class="valve-bracket" d="M' + xa + ' ' + (yv + 3) + 'L' + xa + ' ' + yv + 'L' + xb + ' ' + yv + 'L' + xb + ' ' + (yv + 3) + '"/>';
    });
    noz.forEach(function (n) {
      var st = n.level <= 0 ? 'blocked' : n.level >= 1 ? 'healthy' : 'weak';
      if (n.level > 0) {
        s += '<path class="spray' + (st === 'weak' ? ' weak' : '') + '" d="M' + X(n.pos) + ' ' + (yN + r) + 'L' +
          (X(n.pos) - pitch * 0.62) + ' ' + yRoll + 'L' + (X(n.pos) + pitch * 0.62) + ' ' + yRoll + 'Z"/>';
      }
    });
    noz.forEach(function (n) {
      var st = n.level === null || n.level === undefined ? 'healthy' : n.level <= 0 ? 'blocked' : n.level >= 1 ? 'healthy' : 'weak';
      var words = 'Nozzle ' + n.number + ': ' + (n.unknown ? 'not checked (the model uses full flow)' : st === 'healthy' ? 'healthy' : st === 'weak' ? 'weak (flow ' + sig(n.level, 2) + ')' : 'blocked') +
        ', at ' + mmInt(n.pos - o.edge) + ' from the strip edge' + (n.events ? '; ' + n.events : '');
      var focus = o.interactive === 'nozzles' ? rvAttr('n' + n.index, X(n.pos)) + ' role="button" data-noz="' + n.index + '"' : inter ? rvAttr('n' + n.index, X(n.pos)) : ' tabindex="0"';
      s += '<g class="noz ' + st + (o.interactive === 'nozzles' ? '' : ' mark') + (inter ? ' rv' : '') + '"' + focus + ' aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
        '<circle cx="' + X(n.pos) + '" cy="' + yN + '" r="' + r + '"/>' +
        (st === 'blocked' ? '<path d="M' + (X(n.pos) - r * .6) + ' ' + (yN - r * .6) + 'L' + (X(n.pos) + r * .6) + ' ' + (yN + r * .6) +
          'M' + (X(n.pos) + r * .6) + ' ' + (yN - r * .6) + 'L' + (X(n.pos) - r * .6) + ' ' + (yN + r * .6) + '" stroke="var(--card)" stroke-width="2"/>' : '') +
        (n.events ? '<circle class="valve" cx="' + X(n.pos) + '" cy="' + yN + '" r="' + (r + 3) + '"/>' : '') +
        '</g>';
      if (noz.length <= 40 && (n.number === 1 || n.number % 5 === 0)) {
        s += '<text x="' + X(n.pos) + '" y="' + (yN + r + 15) + '" font-size="13" font-weight="600" text-anchor="middle">' + n.number + '</text>';
      }
    });
    if (fd) {
      var ya = yN - r - 3, xf = X(fd.at_m[0]), tw = fd.words.length * 6.6, right = xf + 8 + tw <= W - 4;
      fd.at_m.forEach(function (x) {
        var xa = X(x);
        s += '<path class="feedarrow" aria-hidden="true" d="M' + xa + ' ' + (ya - 15) + 'V' + ya + 'M' + (xa - 4) + ' ' + (ya - 5) + 'L' + xa + ' ' + ya + 'L' + (xa + 4) + ' ' + (ya - 5) + '"/>';
      });
      // the box first: a focused mark rings its first child (app.css), so the words stay plain
      var bx = right ? xf + 4 : xf - 12 - tw;
      s += '<g class="feedmark mark' + (inter ? ' rv' : '') + '"' + (inter ? rvAttr('f', xf) : ' tabindex="0"') + ' aria-label="' + esc(fd.tip) + '" data-tip="' + esc(fd.tip) + '">' +
        '<rect class="feedbox" x="' + bx.toFixed(1) + '" y="' + (ya - 21) + '" width="' + (tw + 8).toFixed(1) + '" height="17" rx="3"/>' +
        '<text x="' + (right ? xf + 8 : xf - 8) + '" y="' + (ya - 8) + '" font-size="12"' + (right ? '' : ' text-anchor="end"') + '>' + esc(fd.words) + '</text></g>';
    }
    // shapemeter zones (from the server's model): dashed boundaries just above the strip
    if (o.zones && o.zones.length) {
      var yZ = yTop - 7;
      s += '<g class="zones" aria-hidden="true"><line x1="' + X(o.zones[0].start_m) + '" x2="' + X(o.zones[o.zones.length - 1].end_m) + '" y1="' + yZ + '" y2="' + yZ + '"/>';
      o.zones.forEach(function (z, k) {
        s += '<line x1="' + X(z.start_m) + '" x2="' + X(z.start_m) + '" y1="' + (yZ - 6) + '" y2="' + (yTop + 6) + '"/>';
        if (k === o.zones.length - 1) { s += '<line x1="' + X(z.end_m) + '" x2="' + X(z.end_m) + '" y1="' + (yZ - 6) + '" y2="' + (yTop + 6) + '"/>'; }
      });
      s += '</g>';
    }
    // thermal profile of the roll (result only)
    if (hasTh) {
      var z = res.thermal_profile.z_m, d = res.thermal_profile.local_deviation_m;
      var mx = 0;
      d.forEach(function (v) { mx = Math.max(mx, Math.abs(v)); });
      var y0 = yRoll - 14, k = mx > 0 ? 44 / mx : 0, pts = [];
      z.forEach(function (zz, i) { pts.push(X(zz).toFixed(1) + ',' + (y0 - d[i] * k).toFixed(1)); });
      s += '<line x1="' + X(0) + '" x2="' + X(barrel) + '" y1="' + y0 + '" y2="' + y0 + '" class="tick" stroke-dasharray="2 3"/>';
      s += '<polyline class="thermal" points="' + pts.join(' ') + '"/>';
      var ip = 0;
      d.forEach(function (v, i) { if (v > d[ip]) { ip = i; } });
      var tip = 'Roll grows most here (hot stripe): ' + um(d[ip]) + ' at ' + mmInt(z[ip] - o.edge) + ' from the strip edge';
      s += '<g class="mark" tabindex="0" aria-label="' + esc(tip) + '" data-tip="' + esc(tip) + '"><circle cx="' + X(z[ip]) + '" cy="' + (y0 - d[ip] * k) + '" r="5" fill="var(--orange)"/></g>';
      s += '<text x="' + (X(barrel) - 4) + '" y="' + (y0 - 30) + '" font-size="12" text-anchor="end">roll growth (line)</text>';
    }
    // strip
    s += '<rect class="strip" data-strip="1" x="' + X(o.edge) + '" y="' + yTop + '" width="' + (o.width * sx) + '" height="' + (yBot - yTop) + '"/>';
    // predicted positions (result)
    if (res && res.predicted) {
      var tol = res.tolerance_m || 0.01, li = 0;
      res.predicted.forEach(function (p) {
        var st = KIND_STYLE[p.kind] || {dash: '3 3', letter: '?', colour: 'var(--soft)'};
        p.positions_m.forEach(function (x) {
          var words = p.label + ' at ' + mmInt(x - o.edge) + ' from the strip edge (marked ' + st.letter + ')';
          // letters stacked when marks are close, so none hides another (laid out above)
          var lx = letters[li].x, row = letters[li].r, skip = letters[li].skip;
          li += 1;
          s += '<g class="mark" tabindex="0" aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
            '<rect class="pred" x="' + (X(x - tol)) + '" y="' + (yTop + 4) + '" width="' + Math.max(4, 2 * tol * sx) + '" height="' + (yBot - yTop - 8) +
            '" stroke="' + st.colour + '" stroke-dasharray="' + st.dash + '"/>' +
            (skip ? '' : '<text x="' + lx + '" y="' + (yTop - 4 - LETTER_STEP * row) + '" font-size="12" font-weight="700" text-anchor="middle" class="predletter">' + st.letter + '</text>') + '</g>';
        });
      });
    }
    // observed bands
    var bands = o.bands || [];
    bands.forEach(function (b, i) {
      var w = Math.max(5, (b.w || 0.008) * sx);
      var words = 'Band ' + (i + 1) + ' (what you saw) at ' + mmInt(b.x - o.edge) + ' from the strip edge';
      var inter = o.interactive === 'bands', rv = !!o.interactive;
      if (inter) { words += '. Enter: move it with the arrow keys'; }
      s += '<rect class="band' + (inter ? ' rv' : rv ? ' mark rv' : ' mark') + (inter && S.bandMove === i ? ' moving' : '') + '"' + (rv ? rvAttr('b' + i, X(b.x)) : ' tabindex="0"') + (inter ? ' role="slider" aria-valuemin="0" aria-valuemax="' +
        Math.round(o.width * 1000) + '" aria-valuenow="' + Math.round((b.x - o.edge) * 1000) + '" data-band="' + i + '"' : '') +
        ' aria-label="' + esc(words) + '" data-tip="' + esc(words) + '" x="' + (X(b.x) - w / 2) + '" y="' + (yTop + 2) +
        '" width="' + w + '" height="' + (yBot - yTop - 4) + '"/>';
    });
    // matches (result)
    if (res && res.matches) {
      var drawn = {};
      res.matches.forEach(function (m) {
        m.links.forEach(function (l) {
          if (!l.matched || l.predicted_m === null) { return; }
          var key = l.observed_m.toFixed(4);
          if (drawn[key]) { return; }
          drawn[key] = 1;
          var words = 'Your band at ' + mmInt(l.observed_m - o.edge) + ' lies within ' + mmSmall(res.tolerance_m) +
            ' of: ' + m.label.toLowerCase() + ' at ' + mmInt(l.predicted_m - o.edge);
          s += '<g class="mark" tabindex="0" aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
            '<rect class="tol" x="' + X(l.observed_m - res.tolerance_m) + '" y="' + (yBot + 1) + '" width="' + (2 * res.tolerance_m * sx) + '" height="7"/>' +
            '<line class="link" x1="' + X(l.observed_m) + '" x2="' + X(l.predicted_m) + '" y1="' + (yBot + 4) + '" y2="' + (yTop + 6) + '"/></g>';
        });
      });
    }
    // the band numbers last, each in a round badge on top of the band, the candidate boxes and
    // the match lines, so none of them hides a number
    bands.forEach(function (b, i) {
      var yb = yBot - 13;
      s += '<g class="bandnum" aria-hidden="true" style="pointer-events:none"><circle cx="' + X(b.x) + '" cy="' + yb + '" r="8"/>' +
        '<text x="' + X(b.x) + '" y="' + (yb + 4) + '" font-size="12" font-weight="700" text-anchor="middle">' + (i + 1) + '</text></g>';
    });
    // ruler in mm from the strip edge on the header-start side
    var widthMm = o.width * 1000, pxPerMm = o.width * sx / widthMm;
    var step = [50, 100, 200, 250, 500].filter(function (st) { return st * pxPerMm >= 28; })[0] || 500;
    s += '<line class="tick" x1="' + X(o.edge) + '" x2="' + X(o.edge + o.width) + '" y1="' + yRul + '" y2="' + yRul + '"/>';
    for (var t = 0; t <= widthMm + 0.1; t += step) {
      var xx = X(o.edge + t / 1000);
      s += '<line class="tick" x1="' + xx + '" x2="' + xx + '" y1="' + yRul + '" y2="' + (yRul + 6) + '"/>';
      if (t % (step * 2) === 0 || step * pxPerMm >= 55) {
        s += '<text x="' + xx + '" y="' + (yRul + 19) + '" font-size="12" text-anchor="middle" class="softtext">' + t + '</text>';
      }
    }
    s += '<text x="' + X(o.edge) + '" y="' + (yRul + 36) + '" font-size="12" class="softtext">' + (W < 600 ? 'mm from the strip edge nearest nozzle 1' : 'mm across the strip, from the strip edge nearest nozzle 1') + '</text>';
    // the rolling direction: the strip (and every lengthwise band) runs up the page
    var yA = narrow ? yRul + 52 : yRul + 36, xA = narrow ? X(o.edge) + 5 : X(o.edge + o.width) - 5;
    s += '<g class="rolldir" aria-hidden="true"><path d="M' + xA + ' ' + (yA + 2) + 'V' + (yA - 11) + 'M' + (xA - 4) + ' ' + (yA - 7) + 'L' + xA + ' ' + (yA - 12) + 'L' + (xA + 4) + ' ' + (yA - 7) + '"/>' +
      '<text x="' + (narrow ? xA + 9 : xA - 9) + '" y="' + yA + '" font-size="12"' + (narrow ? '' : ' text-anchor="end"') + '>rolling direction</text></g>';
    return s + '</svg>';
  }

  function captionOf(rows) {
    return 'Seen from above: the coolant nozzles ' + (rows > 1 ? 'of the spray bar\'s ' + rows + ' rows are drawn in one line' : 'sit in one row') +
      ' along the work roll, across the strip width, and spray the roll; the strip runs up the page, under the roll.';
  }
  function wrapWords(text, max) {
    var out = [], line = '';
    text.split(' ').forEach(function (w) {
      if (line && (line + ' ' + w).length > max) { out.push(line); line = w; } else { line = line ? line + ' ' + w : w; }
    });
    if (line) { out.push(line); }
    return out;
  }

  function legend(items) {
    return '<ul class="legend">' + items.map(function (it) {
      return '<li><svg viewBox="0 0 30 16" aria-hidden="true">' + it.icon + '</svg>' + esc(it.text) + '</li>';
    }).join('') + '</ul>';
  }
  var LEG_BAND = {icon: '<rect x="11" y="1" width="8" height="14" fill="var(--ink)"/>', text: 'Band you saw (solid)'};
  function legKind(k, label) {
    var st = KIND_STYLE[k] || {dash: '3 3', letter: '?', colour: 'var(--soft)'};
    return {icon: '<rect x="2" y="2" width="26" height="12" fill="none" stroke="' + st.colour + '" stroke-width="2" stroke-dasharray="' + st.dash + '"/>' +
      '<text x="15" y="12.5" font-size="12" font-weight="700" text-anchor="middle">' + st.letter + '</text>', text: st.letter + ': ' + label};
  }

  // nozzles and bands exactly as the server's drawing model has them (effective levels)
  function nozzlesOf(m) {
    var h = m.header;
    if (!h) { return []; }
    return h.nozzles.map(function (n) {
      var ev = n.valve_events.map(function (k) { var e = m.valve_events[k]; return 'valve event: flow ' + sig(e.level, 2) + ' for ' + sig(e.duration_s, 3) + ' s from ' + sig(e.start_s, 3) + ' s'; });
      return {pos: n.position_m, index: n.index, number: n.number, level: n.level, unknown: !h.levels_known, events: ev.join('; ')};
    });
  }
  function bandsOf(m, withWidth) {
    var bw = m.bands.band_width_m;
    return m.bands.positions_m.map(function (x) { return {x: x, w: withWidth && isNum(bw) ? bw : null}; });
  }
  function rowCount(m) { return m.spray_rows && m.spray_rows.rows ? m.spray_rows.rows.length : 1; }
  function stripArgs(m) { return {barrel: m.strip.barrel_length_m, edge: m.strip.edge_m, width: m.strip.width_m}; }
  function zonesOf(m) { return m.shapemeter ? m.shapemeter.zones : null; }
  // the shapemeter zones in words, beside the drawing (the drawing's zone lines are not focusable)
  function zonesNote(m) {
    var sm = m.shapemeter;
    if (!sm) { return ''; }
    var edge = m.strip.edge_m, z = sm.zones;
    var counts = {}; z.forEach(function (x) { var n = x.nozzle_numbers.length; counts[n] = (counts[n] || 0) + 1; });
    var per = Object.keys(counts).sort().map(function (n) { return counts[n] + ' zone' + (counts[n] > 1 ? 's' : '') + ' with ' + n + ' nozzle' + (n === '1' ? '' : 's'); }).join(', ');
    return '<p class="small">Shapemeter: ' + sm.zone_count + ' zones (dashed lines just above the strip) from ' + mmInt(z[0].start_m - edge) + ' to ' + mmInt(z[z.length - 1].end_m - edge) +
      ' from the strip edge; ' + per + '.' + (sm.uncovered_strip_width_m > 0.0005 ? ' The zones do not cover ' + mmInt(sm.uncovered_strip_width_m) + ' of the strip.' : '') + '</p>' +
      '<details class="more"><summary>The zones as a list</summary><ul class="small">' + z.map(function (x) {
        return '<li>Zone ' + (x.index + 1) + ': ' + mmInt(x.start_m - edge) + ' to ' + mmInt(x.end_m - edge) + ' from the strip edge' + (x.nozzle_numbers.length ? ', nozzle ' + x.nozzle_numbers.join(', ') : ', no nozzle') + '</li>';
      }).join('') + '</ul></details>';
  }

  function bandsInput(q, ctx) { return '<div data-view="bands">' + VIEWS.bands() + '</div>'; }
  function bandsView() {
    var m = model();
    var pos = m.bands.from_edge_mm;
    var a = stripArgs(m);
    var svg = drawStrip({id: 'strip-input', label: 'Top view of the strip. Click or tap on the strip to add a band; drag a band to move it. With the keyboard the drawing is one stop: the arrow keys go from mark to mark, Enter on a band moves it with the arrow keys, Delete removes it, Escape leaves the drawing.',
      barrel: a.barrel, edge: a.edge, width: a.width,
      nozzles: nozzlesOf(m), bands: bandsOf(m, true), interactive: 'bands', zones: zonesOf(m), rows: rowCount(m)});
    var list = '<ol class="poslist" aria-label="Band positions">' + pos.map(function (mm, i) {
      return '<li><label for="bp-' + i + '">Band ' + (i + 1) + '</label><input type="number" step="1" id="bp-' + i + '" data-bandpos="' + i +
        '" value="' + esc(mm) + '"><span class="unit">mm</span><button type="button" class="btn" data-band-del="' + i +
        '" aria-label="Delete band ' + (i + 1) + '">Delete</button></li>';
    }).join('') + '</ol>';
    return staleNote() + '<div class="drawing' + (staleShown() ? ' stale' : '') + '"><div>' + svg + legend([LEG_BAND, {icon: '<circle cx="15" cy="8" r="6" fill="var(--card)" stroke="var(--ink)"/>', text: 'Coolant nozzle (for orientation)'}]) +
      '</div><div class="side">' + (pos.length ? list : '<p class="empty">No bands placed yet. Click on the strip, or add one here.</p>') +
      '<div class="numrow"><label class="sr" for="bp-new">New band position in mm</label><input type="number" step="1" id="bp-new" placeholder="mm from edge" aria-describedby="bp-err">' +
      '<button type="button" class="btn" data-band-add="1">Add band</button></div><p class="err" id="bp-err" role="alert">' + esc(S.bandErr || '') + '</p>' +
      '<p class="small soft">Strip ' + mmInt(m.strip.width_m) + ' wide. ' + (pos.length ? '<button type="button" class="btn link" data-band-clear="1">Clear all ("Don\'t know")</button>' : '') + '</p></div></div>';
  }

  function nozzleInput(q, ctx) { return '<div data-view="nozzles">' + VIEWS.nozzles() + '</div>'; }
  function nozzlesView() {
    var m = model(), h = m.header;
    if (!h) {
      return '<p class="empty">This starting point has no spray header model, so nozzles cannot be marked here.</p>';
    }
    var a = stripArgs(m);
    var svg = drawStrip({id: 'strip-nozzles', label: 'Spray header over the strip. Click a nozzle to cycle healthy, weak and blocked. With the keyboard the drawing is one stop: the arrow keys go from nozzle to nozzle, Enter or Space changes one, Escape leaves the drawing.',
      barrel: a.barrel, edge: a.edge, width: a.width,
      nozzles: nozzlesOf(m), bands: bandsOf(m, false), interactive: 'nozzles', zones: zonesOf(m),
      valves: m.control_zones ? m.control_zones.valves : null, rows: rowCount(m), spacing: h.spacing_words || '', feed: h.feed || null});
    var known = h.levels_known, lst = '';
    if (known) {
      lst = '<details class="more"' + (S.nozListOpen ? ' open' : '') + ' data-nozlist="1"><summary>Nozzle list (flow level of each nozzle, 1 = full, 0 = blocked)</summary><div class="nozlist">' +
        h.nozzles.map(function (n) {
          return '<label for="nz-' + n.index + '">Nozzle ' + n.number + '<input type="number" min="0" max="1" step="0.05" id="nz-' + n.index + '" data-nozlevel="' + n.index + '" value="' + esc(n.level) + '"></label>';
        }).join('') + '</div></details>';
    }
    var ev = m.valve_events.length ? '<p class="small">Valve events (dotted ring on the drawing): ' + esc(m.valve_events.map(function (e) {
      return 'nozzle' + (e.numbers.length > 1 ? 's ' : ' ') + e.numbers.join(', ') + ' at flow ' + sig(e.level, 2) + ' for ' + sig(e.duration_s, 3) + ' s';
    }).join('; ')) + '.</p>' : '';
    return staleNote() + '<div class="' + (staleShown() ? 'stale' : '') + '">' + svg + legend([{icon: '<circle cx="15" cy="8" r="6" fill="var(--card)" stroke="var(--ink)" stroke-width="1.5"/>', text: 'Healthy'},
      {icon: '<circle cx="15" cy="8" r="6" fill="url(#half)" stroke="var(--ink)" stroke-width="1.5"/>', text: 'Weak (flow ' + M.weak_nozzle_level + ')'},
      {icon: '<circle cx="15" cy="8" r="6" fill="var(--ink)" stroke="var(--ink)"/>', text: 'Blocked'}].concat(isSetup() ? [] : [LEG_BAND]).concat(m.valve_events.length ? [{icon: '<circle cx="15" cy="8" r="6" fill="none" stroke="var(--blue)" stroke-width="1.5" stroke-dasharray="2 2"/>', text: 'Valve event'}] : [])) +
      '<p class="small" aria-live="polite" data-nozstatus="1">' + (known ? (h.weak + ' weak, ' + h.blocked + ' blocked of ' + h.nozzles.length +
      ' nozzles. <button type="button" class="btn link" data-noz-reset="1">Set back to "Don\'t know"</button>') :
      'Nozzle state: "Don\'t know" (nobody has checked; the model uses full flow). Click a nozzle to mark it; the others then count as healthy.') + '</p>' +
      (known ? '' : '<button type="button" class="btn" data-noz-init="1">All nozzles checked and healthy</button>') + ev + zonesNote(m) + lst + '</div>';
  }

  // "Blocked nozzles (by number)": a view of the level-0 nozzles of the drawing that edits them
  function blockedView() {
    var m = model(), h = m.header;
    if (!h) { return '<p class="empty">This starting point has no spray header model.</p>'; }
    var nums = h.levels_known ? h.nozzles.filter(function (n) { return n.level <= 0; }).map(function (n) { return n.number; }) : [];
    return '<div class="numrow"><input type="text" class="wide" id="f-in-blocked_nozzles" data-nozedit="blocked" value="' + esc(nums.join(', ')) +
      '" placeholder="' + (h.levels_known ? 'none' : "Don't know") + '" aria-describedby="f-h-blocked_nozzles"><span class="small soft">separate with commas</span></div>';
  }
  // the coverage check's blocked nozzles: the drawing's marks when it is the same header
  function coverageView() {
    var m = model(), c = m.coverage;
    if (!c) { return '<p class="empty">This starting point has no simple coverage check.</p>'; }
    if (c.same_header) {
      return '<p class="small">Same spray header as the drawing above, so the coverage check uses its marks (weak and blocked count as not spraying). Now: ' +
        (c.blocked_numbers.length ? 'nozzle' + (c.blocked_numbers.length > 1 ? 's ' : ' ') + esc(c.blocked_numbers.join(', ')) : 'none') + '.</p>';
    }
    return null;
  }
  // why the coverage check has its own numbers when its header is not the one drawn
  function coverageNote() {
    var m = model(), c = m.coverage;
    if (!c || c.same_header) { return ''; }
    return '<p class="small">' + (m.header ? 'The simple coverage check in this case uses its own header' : 'This starting point has no spray header model; the simple coverage check uses a header') +
      ' of ' + c.count + ' nozzles (barrel ' + mmInt(c.barrel_length_m) + ', pitch ' + mmSmall(c.pitch_m) + ')' + (m.header ? ', not the header drawn above, so its blocked nozzles are entered here.' : '. Its blocked nozzles are entered here.') +
      ' Now: ' + (c.blocked_numbers.length ? esc(c.blocked_numbers.join(', ')) : 'none') + '.</p>';
  }
  // the route row's control (SPEC24 package 10 review): a mark on the pass the model takes as
  // the pass (from the drawing model of the built case), a short button on every other row
  function routePassHtml(i) {
    var r = model().route, row = r && r.rows ? r.rows[i] : null;
    if (row && row.is_pass) { return '<span class="ispass"><span aria-hidden="true">✓ </span>' + (isSetup() ? 'pass under study' : 'the pass') + '</span>'; }
    return '<button type="button" class="btn link nowrap" data-route-use="' + i + '">' + (isSetup() ? 'Study this pass' : 'Use as the pass') + '</button>';
  }
  function routeView() {
    var r = model().route;
    if (!r.rows.length) { return '<p class="small soft">' + (isSetup() ? 'No passes entered: the route is the pass under study alone.' : 'No other passes entered.') + '</p>'; }
    var hits = r.rows.filter(function (x) { return x.is_pass; }).map(function (x) { return '"' + (x.label || 'unnamed') + '"'; });
    var who = isSetup() ? 'The pass under study' : 'The pass where the bands show';
    return '<p class="small" role="status">' + (hits.length ? who + ' is the same as route pass ' + esc(hits.join(', ')) + '.' :
      isSetup() ? 'The pass under study is not one of the route passes: the route is checked pass by pass, each pass as its own case.' :
      'The pass where the bands show is not one of the route passes: the tool treats it as one more pass.') +
      (r.computed_replaces ? ' The run replaces flow stress or friction with computed values and compares the passes again.' : '') + '</p>' +
      (r.extra_time ? '<p class="small banner" role="status">' + esc(r.extra_time) + '</p>' : '');
  }
  // the rows of the spray bar (SPEC23 package 11), each from the engine's own row layout: one
  // line of nozzles per row on the barrel scale of the header drawing
  function rowsView() {
    var m = model(), sr = m.spray_rows;
    if (!sr || !sr.rows.length) { return ''; }
    var a = stripArgs(m), w = drawW('rows'), barrel = a.barrel || 1.5, sx = (w - ML - MR) / barrel;
    function X(z) { return ML + z * sx; }
    // review of SPEC29 packages 18 and 19: each row's words wrap to the drawing width (the
    // phone cut them), and the drawing is tall enough for the label of the strip
    var maxc = Math.max(30, Math.floor((w - ML - MR) / 6.6)), LINE = 14;
    var rows = sr.rows.map(function (r) {
      var words = 'Row ' + r.number + ': ' + r.role_words + ', ' + sig(r.flow_share * 100, 3) + ' % of the flow, ' +
        (r.stays_on ? 'stays on when its zone closes' : r.zone_controlled ? 'switched by the flatness zones' : 'not switched by the zones') +
        (isNum(r.coolant_temperature_k) ? ', coolant ' + sig(r.coolant_temperature_k - 273.15, 3) + ' °C' : '') + '; ' + r.positions_m.length + ' nozzles';
      return {r: r, lines: wrapWords(words, maxc)};
    });
    var ys = [], yy = 22;
    rows.forEach(function (x) { ys.push(yy); yy += 20 + LINE * x.lines.length; });
    var yb = yy - 2, H = yb + 34;
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '"' + dwAttr('rows', w) + ' role="group" aria-label="The rows of the spray bar, one line of nozzles per row">';
    s += '<rect class="roll" x="' + X(0) + '" y="6" width="' + (barrel * sx) + '" height="' + (yb - 10) + '"/>';
    rows.forEach(function (x, k) {
      var r = x.r, y = ys[k];
      r.positions_m.forEach(function (z, i) {
        var t = 'Row ' + r.number + ', nozzle ' + (i + 1) + ': ' + mmInt(z - a.edge) + ' from the strip edge';
        s += '<circle class="rownoz' + (r.stays_on ? ' on' : '') + '" cx="' + X(z).toFixed(1) + '" cy="' + y + '" r="3.5" tabindex="0" data-tip="' + esc(t) + '" aria-label="' + esc(t) + '"/>';
      });
      x.lines.forEach(function (ln, n) {
        s += '<text x="' + X(0) + '" y="' + (y + 18 + LINE * n) + '" font-size="12" class="dlab">' + esc(ln) + '</text>';
      });
    });
    s += '<rect x="' + X(a.edge) + '" y="' + yb + '" width="' + (a.width * sx) + '" height="8" fill="var(--strip)"/>';
    s += '<text x="' + X(a.edge) + '" y="' + (yb + 24) + '" font-size="12" class="softtext">the strip</text></svg>';
    return '<div class="fig">' + s + '</div><p class="small soft">Drawn from the rows as the run will lay them out (filled: a row that stays on when its zone closes).</p>';
  }

  // the roll outline of the roll model (SPEC23 package 11): the barrels, the backup-roll bearing
  // centres and the work-roll bending cylinders about the mill centre, as the run reads them
  function rollOutlineView() {
    var o = model().roll_outline;
    if (!o) { return ''; }
    var w = Math.min(760, drawW('rolloutline')), span = Math.max(o.bearing_centres_m, o.bending_centres_m, o.work_barrel_m, o.backup_barrel_m) * 1.08;
    var sx = (w - 20) / span, cx = w / 2;
    function X(dx) { return cx + dx * sx; }
    var yb = 34, hb = 34, yw = yb + hb + 6, hw = 18, ys = yw + hw + 4, H = ys + 58;
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '"' + dwAttr('rolloutline', w) + ' role="group" aria-label="Roll outline of the roll model: barrels, bearing centres and bending cylinders">';
    s += '<rect class="roll" x="' + X(-o.backup_barrel_m / 2) + '" y="' + yb + '" width="' + (o.backup_barrel_m * sx) + '" height="' + hb + '"/>';
    s += '<rect class="roll" x="' + X(-o.work_barrel_m / 2) + '" y="' + yw + '" width="' + (o.work_barrel_m * sx) + '" height="' + hw + '"/>';
    s += '<text x="' + X(0) + '" y="' + (yb + hb / 2 + 4) + '" font-size="12" text-anchor="middle" class="softtext">backup roll, barrel ' + mmInt(o.backup_barrel_m) + '</text>';
    s += '<text x="' + X(0) + '" y="' + (yw + hw / 2 + 4) + '" font-size="12" text-anchor="middle" class="softtext">work roll, barrel ' + mmInt(o.work_barrel_m) + '</text>';
    [-1, 1].forEach(function (sd) {
      var xb = X(sd * o.bearing_centres_m / 2), xj = X(sd * o.bending_centres_m / 2);
      var tb = 'Backup-roll bearing centre: ' + mmInt(o.bearing_centres_m / 2) + ' from the mill centre (' + mmInt(o.bearing_centres_m) + ' apart)';
      var tj = 'Work-roll bending cylinder: ' + mmInt(o.bending_centres_m / 2) + ' from the mill centre (' + mmInt(o.bending_centres_m) + ' apart); it pushes back on the ' + (o.bending_reaction === 'backup_chock' ? 'backup-roll chocks' : 'housing');
      s += '<g class="mark" tabindex="0" data-tip="' + esc(tb) + '" aria-label="' + esc(tb) + '"><path class="bearing" d="M' + xb + ' ' + (yb + hb / 2 - 9) + 'L' + (xb + 8) + ' ' + (yb + hb / 2 + 7) + 'L' + (xb - 8) + ' ' + (yb + hb / 2 + 7) + 'Z"/></g>';
      s += '<g class="mark" tabindex="0" data-tip="' + esc(tj) + '" aria-label="' + esc(tj) + '"><path class="bender" d="M' + xj + ' ' + (yw + hw / 2 - 7) + 'L' + xj + ' ' + (yw + hw / 2 + 7) + 'M' + (xj - 5) + ' ' + (yw + hw / 2) + 'L' + (xj + 5) + ' ' + (yw + hw / 2) + '"/></g>';
    });
    s += '<text x="' + X(0) + '" y="' + (yb - 10) + '" font-size="12" text-anchor="middle">bearing centres ' + mmInt(o.bearing_centres_m) + ' apart (triangles)</text>';
    s += '<line class="tick" x1="' + X(-o.bending_centres_m / 2) + '" x2="' + X(o.bending_centres_m / 2) + '" y1="' + (ys + 18) + '" y2="' + (ys + 18) + '"/>';
    s += '<text x="' + X(0) + '" y="' + (ys + 34) + '" font-size="12" text-anchor="middle">bending cylinders ' + mmInt(o.bending_centres_m) + ' apart (crosses)</text>';
    s += '<text x="' + X(0) + '" y="' + (ys + 50) + '" font-size="12" text-anchor="middle" class="softtext">bending in use ' + sig(o.bending_n_per_chock / 1e3, 3) + ' kN per chock</text></svg>';
    return '<div class="fig">' + s + '</div>';
  }

  var VIEWS = {bands: bandsView, nozzles: nozzlesView, blocked: blockedView, route: routeView,
    coverage: function () { return coverageView() || ''; }, covnote: coverageNote,
    rows: rowsView, rolloutline: rollOutlineView, tclass: tclassView, setupline: setupLineHtml,
    routeest: routeEstimateHtml, passfric: passFricHtml, passest: passEstHtml,
    standmod: function () { return standLineHtml('modulus_line'); }, standhouse: function () { return standLineHtml('housing_line'); }};

  // ------------------------------------------------------------------ tooltips
  var tipEl = null;
  function showTip(target) {
    var t = target.getAttribute('data-tip');
    if (!t) { return; }
    if (!tipEl) { tipEl = document.createElement('div'); tipEl.className = 'tip'; tipEl.setAttribute('role', 'tooltip'); document.body.appendChild(tipEl); }
    tipEl.textContent = t;
    var r = target.getBoundingClientRect();
    tipEl.style.display = 'block';
    var x = Math.min(window.innerWidth - tipEl.offsetWidth - 8, Math.max(8, r.left + r.width / 2 - tipEl.offsetWidth / 2));
    var y = r.top - tipEl.offsetHeight - 8;
    // a mark of an add-on chart: the tip goes under the chart, clear of the card's takeaway and
    // of the labels drawn on the chart (above it only when there is no room below)
    var fig = target.closest && target.closest('.addon .fig svg');
    if (fig) {
      var fr = fig.getBoundingClientRect();
      y = fr.bottom + 6;
      if (y + tipEl.offsetHeight > window.innerHeight - 8) { y = Math.max(8, fr.top - tipEl.offsetHeight - 6); }
    } else if (y < 8) { y = r.bottom + 8; }
    tipEl.style.left = x + 'px'; tipEl.style.top = y + 'px';
  }
  function hideTip() { if (tipEl) { tipEl.style.display = 'none'; } }
  // ------------------------------------------------------------------ pictograms (one per cause)
  // Simple labelled sketches of the mechanism in each cause's description; no added physics.
  var STRK = ' fill="none" stroke="var(--ink)" stroke-width="2"';
  function T(x, y, s, a) { return '<text class="lbl" x="' + x + '" y="' + y + '" font-size="9"' + (a ? ' text-anchor="' + a + '"' : '') + '>' + s + '</text>'; }
  function strip(y) { return '<rect x="6" y="' + y + '" width="108" height="14" fill="var(--strip)" stroke="var(--strip-edge)"/>'; }
  // a top view of the strip runs up the page, as in the strip drawing: this arrow stands beside it
  var UP = '<path d="M64 60V8m-4 6l4-6 4 6" fill="none" stroke="var(--ink)" stroke-width="1.5"/>' + T(70, 30, 'rolling') + T(70, 41, 'direction');
  function roll(cx, cy, r) { return '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>'; }
  var PICTOS = {
    nozzle: '<rect x="8" y="6" width="104" height="6" fill="var(--soft)"/>' +
      [20, 46, 72, 98].map(function (x, i) {
        return i === 2 ? '<circle cx="' + x + '" cy="16" r="5" fill="var(--ink)"/><path d="M' + (x - 3) + ' 13l6 6m0-6l-6 6" stroke="var(--card)" stroke-width="1.5"/>'
          : '<circle cx="' + x + '" cy="16" r="5" fill="var(--card)" stroke="var(--ink)"/><path d="M' + x + ' 21l-10 22h20z" fill="var(--blue)" opacity=".3"/>';
      }).join('') + '<rect x="6" y="44" width="108" height="16" rx="3" fill="var(--panel)" stroke="var(--ink)"/>' +
      '<path d="M60 44q12-9 24 0" fill="var(--orange)" stroke="var(--orange)"/>' + strip(62) + T(72, 36, 'blocked', 'middle') + T(110, 75, 'loose band', 'end'),
    zone_valve: '<rect x="8" y="6" width="104" height="6" fill="var(--soft)"/><path d="M62 4l12 10v-10l-12 10z" fill="var(--ink)"/>' +
      '<rect x="6" y="40" width="108" height="16" rx="3" fill="var(--panel)" stroke="var(--ink)"/><path d="M56 40q12-8 24 0" fill="var(--orange)" stroke="var(--orange)"/>' +
      '<circle cx="24" cy="26" r="9"' + STRK + '/><path d="M24 26v-6m0 6h5"' + STRK + '/>' + strip(60) + T(80, 28, 'valve off') + T(110, 74, 'comes and goes', 'end'),
    roll_band: '<ellipse cx="60" cy="30" rx="50" ry="16" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' +
      '<rect x="64" y="14" width="10" height="32" fill="url(#hatch)" stroke="var(--ink)"/>' + strip(54) + '<rect x="64" y="54" width="10" height="14" fill="var(--ink)" opacity=".5"/>' +
      T(78, 12, 'worn band') + T(110, 78, 'same place', 'end'),
    grinder: '<ellipse cx="54" cy="30" rx="46" ry="16" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' +
      [20, 30, 40, 50, 60, 70, 80].map(function (x) { return '<path d="M' + x + ' 16l8 28" stroke="var(--soft)"/>'; }).join('') +
      '<circle cx="106" cy="28" r="10"' + STRK + '/>' + strip(56) + T(106, 50, 'grinder', 'middle') + T(8, 78, 'fine spiral lines'),
    coil_ridge: '<circle cx="44" cy="38" r="30"' + STRK + '/><circle cx="44" cy="38" r="20"' + STRK + '/><circle cx="44" cy="38" r="9"' + STRK + '/>' +
      '<path d="M44 8q6-5 0-10M44 18q6-5 0-10" stroke="var(--orange)" stroke-width="3" fill="none"/>' + T(80, 20, 'ridge builds') + T(80, 32, 'up lap on') + T(80, 44, 'lap'),
    troughs: roll(14, 40, 10) + roll(106, 40, 10) + '<path d="M14 30h92M14 50h92" stroke="var(--strip-edge)"/>' +
      '<path d="M24 36q10 4 20 0t20 0t20 0t18 0M24 44q10 4 20 0t20 0t20 0t18 0" fill="none" stroke="var(--ink)"/>' + T(60, 70, 'troughs in the free span', 'middle'),
    profile: '<path d="M8 50q10-14 20 0t20 0h40q10 14 20 0t4 0" fill="none" stroke="var(--ink)" stroke-width="2"/>' +
      '<rect x="8" y="56" width="104" height="10" fill="var(--strip)" stroke="var(--strip-edge)"/>' + T(60, 24, 'edge waves', 'middle') + T(60, 78, 'across the width', 'middle'),
    oil_film: roll(60, 20, 16) + '<path d="M10 40h100" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M44 37q8-5 16 0" stroke="var(--blue)" stroke-width="3" fill="none"/>' +
      '<rect x="70" y="44" width="12" height="20" fill="var(--soft)" opacity=".45"/>' + strip(60) + T(8, 56, 'thin film') + T(110, 78, 'milky streak', 'end'),
    drips: '<rect x="20" y="6" width="80" height="8" fill="var(--soft)"/>' +
      [40, 62, 84].map(function (x) { return '<path d="M' + x + ' 18q-5 9 0 12q5-3 0-12z" fill="var(--blue)"/>'; }).join('') +
      strip(48) + '<ellipse cx="62" cy="55" rx="10" ry="4" fill="var(--soft)" opacity=".6"/>' + T(60, 76, 'stain after annealing', 'middle'),
    tension_lines: '<rect x="8" y="4" width="48" height="58" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      [14, 20, 26, 32, 38, 44, 50].map(function (x) { return '<path d="M' + x + ' 4v58" stroke="var(--ink)" stroke-width=".8"/>'; }).join('') +
      UP + T(8, 74, 'low tension: fine lines'),
    chatter: roll(40, 18, 12) + roll(40, 52, 12) + '<path d="M58 14q4 4 0 8M64 10q6 8 0 16M58 48q4 4 0 8M64 44q6 8 0 16" fill="none" stroke="var(--orange)" stroke-width="2"/>' +
      '<path d="M4 35h112" stroke="var(--strip-edge)" stroke-width="5"/>' + [76, 86, 96, 106].map(function (x) { return '<path d="M' + x + ' 31v8" stroke="var(--ink)" stroke-width="2"/>'; }).join('') +
      T(72, 76, 'gap opens and closes'),
    stack_resonance: roll(30, 12, 9) + roll(30, 30, 6) + roll(30, 44, 6) + roll(30, 62, 9) +
      '<path d="M44 26v-6m0 0l-3 4m3-4l3 4M44 40v-6m0 0l-3 4m3-4l3 4" stroke="var(--orange)" stroke-width="2" fill="none"/>' +
      '<path d="M52 37h64" stroke="var(--strip-edge)" stroke-width="4"/>' + T(58, 20, 'work rolls move') + T(58, 30, 'together (500-1200 Hz)'),
    work_roll_mark: roll(30, 26, 18) + '<circle cx="30" cy="44" r="3" fill="var(--orange)"/>' + '<path d="M4 50h112" stroke="var(--strip-edge)" stroke-width="5"/>' +
      [30, 72, 114].map(function (x) { return '<path d="M' + x + ' 46v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      '<path d="M30 62h42m-4-3l4 3-4 3" stroke="var(--ink)" fill="none"/>' + T(34, 76, 'once per work-roll turn'),
    backup_roll_mark: roll(32, 20, 17) + roll(32, 45, 8) + '<circle cx="32" cy="3" r="3" fill="var(--orange)"/>' +
      '<path d="M4 56h112" stroke="var(--strip-edge)" stroke-width="5"/>' + [40, 100].map(function (x) { return '<path d="M' + x + ' 52v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      T(56, 22, 'mark on backup roll') + T(60, 74, 'once per backup-roll turn', 'middle'),
    bearing_gear: '<circle cx="34" cy="36" r="20"' + STRK + '/>' +
      [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map(function (a) {
        var r = a * Math.PI / 180; return '<path d="M' + (34 + 20 * Math.cos(r)).toFixed(1) + ' ' + (36 + 20 * Math.sin(r)).toFixed(1) + 'L' + (34 + 26 * Math.cos(r)).toFixed(1) + ' ' + (36 + 26 * Math.sin(r)).toFixed(1) + '" stroke="var(--ink)" stroke-width="3"/>';
      }).join('') + '<circle cx="34" cy="36" r="6" fill="var(--ink)"/>' + T(66, 30, 'fixed multiple') + T(66, 42, 'of roll turns'),
    drive_twist: '<rect x="6" y="28" width="24" height="20" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' + roll(102, 38, 12) +
      '<path d="M30 38h60" stroke="var(--ink)" stroke-width="4"/><path d="M50 26q8 12 0 24M62 26q8 12 0 24" fill="none" stroke="var(--orange)" stroke-width="2"/>' +
      T(18, 22, 'motor', 'middle') + T(60, 66, 'shaft twists 5-30 Hz', 'middle'),
    coil_mark: '<circle cx="34" cy="38" r="28"' + STRK + '/><circle cx="34" cy="38" r="8"' + STRK + '/><path d="M34 10v8" stroke="var(--orange)" stroke-width="4"/>' +
      '<path d="M62 38h54" stroke="var(--strip-edge)" stroke-width="5"/>' + [70, 110].map(function (x) { return '<path d="M' + x + ' 34v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      T(90, 26, 'once per coil turn', 'middle'),
    yield_bend: roll(60, 46, 16) + '<path d="M6 22q40 0 54 8q14 8 54-8" fill="none" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M44 20l3 8M52 22l3 8M66 22l3 8" stroke="var(--ink)"/>' + T(60, 76, 'yields unevenly when bent', 'middle'),
    herringbone: '<rect x="8" y="4" width="48" height="58" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      [18, 31, 44, 57].map(function (y) { return '<path d="M12 ' + y + 'l20-9 20 9" fill="none" stroke="var(--ink)" stroke-width="2"/>'; }).join('') +
      UP + T(8, 74, 'V-shaped marks'),
    skid: roll(40, 24, 16) + '<path d="M4 44h112" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M60 24h22m-5-4l5 4-5 4M60 52h12m-4-3l4 3-4 3" stroke="var(--orange)" stroke-width="2" fill="none"/>' +
      '<path d="M84 40l6 8M92 40l3 8" stroke="var(--ink)"/>' + T(86, 22, 'roll slides') + T(60, 74, 'skid marks', 'middle')
  };
  function picto(key, big) {
    return '<svg viewBox="0 0 120 80" class="' + (big ? 'big' : 'mini') + '" role="img" aria-label="' + esc(big ? 'Sketch of this cause' : '') + '"' +
      (big ? '' : ' aria-hidden="true"') + '><defs><pattern id="hatch-' + key + '" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<rect width="2" height="5" fill="var(--soft)"/></pattern></defs>' + (PICTOS[key] || '').replace(/url\(#hatch\)/g, 'url(#hatch-' + key + ')') +
      '</svg>';
  }

  // ------------------------------------------------------------------ along the strip
  function alongSvg(av, names) {
    var L = av.strip_length_m || 1, w = drawW(), sx = (w - 40) / L, H = 150;
    var rg = av.predicted_range;            // issue 100: a range instead of one spacing
    function X(m) { return 20 + m * sx; }
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '" role="group" aria-label="Marks along a length of strip: what you measured against the spacing of the best-fitting candidate' + (rg ? '. ' + esc(rg.text_alternative) : '') + '">';
    s += '<rect class="strip" x="20" y="20" width="' + (w - 40) + '" height="44"/><rect class="strip" x="20" y="82" width="' + (w - 40) + '" height="44"/>';
    s += '<text x="20" y="14" font-size="13" font-weight="700">What you measured' + (isNum(av.observed_pitch_m) ? ': spacing ' + sig(av.observed_pitch_m * 1000, 3) + ' mm' +
      (isNum(av.observed_at_exit_speed_m_s) ? ' at ' + mpm(av.observed_at_exit_speed_m_s) : '') : ': no spacing entered') + '</text>';
    if (isNum(av.observed_pitch_m) && av.observed_pitch_m > 0) {
      for (var x = 0; x <= L + 1e-9 && x / av.observed_pitch_m < 400; x += av.observed_pitch_m) {
        s += '<line x1="' + X(x) + '" x2="' + X(x) + '" y1="22" y2="62" stroke="var(--ink)" stroke-width="2.5"/>';
      }
    }
    var nm = av.hypothesis_name || 'no candidate with a spacing';
    s += '<text x="20" y="77" font-size="13" font-weight="700">' + esc(nm) + (isNum(av.predicted_pitch_m) ? ': spacing ' + sig(av.predicted_pitch_m * 1000, 3) + ' mm (model)' : rg ? ': spacing ' + esc(rg.range_words) + ' (model)' : '') + '</text>';
    if (rg) {
      s += '<line x1="' + X(0) + '" x2="' + X(0) + '" y1="84" y2="124" stroke="var(--orange)" stroke-width="2.5" stroke-dasharray="5 3"/>';
      rg.bands_m.forEach(function (b) {
        s += '<rect class="sliprange" x="' + X(b[0]) + '" y="84" width="' + (X(Math.min(b[1], L)) - X(b[0])) + '" height="40" fill="var(--orange)" fill-opacity=".3" stroke="var(--orange)" stroke-width="1.5"/>';
      });
    }
    if (isNum(av.predicted_pitch_m) && av.predicted_pitch_m > 0) {
      for (var y = 0; y <= L + 1e-9 && y / av.predicted_pitch_m < 400; y += av.predicted_pitch_m) {
        s += '<line x1="' + X(y) + '" x2="' + X(y) + '" y1="84" y2="124" stroke="var(--orange)" stroke-width="2.5" stroke-dasharray="5 3"/>';
      }
    }
    var step = L <= 1 ? 0.1 : L <= 5 ? 0.5 : 1;
    for (var t = 0; t <= L + 1e-9; t += step) {
      s += '<line class="tick" x1="' + X(t) + '" x2="' + X(t) + '" y1="128" y2="134"/><text x="' + X(t) + '" y="146" font-size="12" text-anchor="middle" class="softtext">' + sig(t, 3) + ' m</text>';
    }
    return s + '</svg>';
  }

  // a gauge for an axis label: always µm, so that one axis never mixes mm and µm
  function um(m) { return isNum(m) ? sig(m * 1e6, 3) : '–'; }

  // ------------------------------------------------------------------ front screen
  // SPEC24 package 10: "What do you want to solve?", one card per way in (band_plain.WAYS_IN)
  // issue 99: "Find causes" shows the kinds of fault of step 1's kind question, each a button that
  // starts there with that kind chosen; "Check a set-up" what a check covers (band_plain.SETUP_COVERS)
  var WAY_ART = {
    causes: '<svg viewBox="0 0 160 80" aria-hidden="true"><rect x="6" y="4" width="98" height="72" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      '<rect x="26" y="4" width="6" height="72" fill="var(--ink)"/><rect x="62" y="4" width="5" height="72" fill="var(--ink)" opacity=".7"/>' +
      '<circle cx="126" cy="34" r="16" fill="none" stroke="var(--ink)" stroke-width="3"/><path d="M137 46l14 14" stroke="var(--ink)" stroke-width="5" stroke-linecap="round"/></svg>',
    setup: '<svg viewBox="0 0 160 80" aria-hidden="true">' + [0, 1, 2, 3].map(function (i) {
      var x = 8 + i * 38, w = 30 - i * 5;
      return '<rect x="' + x + '" y="' + (22 + i * 3) + '" width="' + w + '" height="' + (36 - i * 6) + '" rx="2" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
        '<rect x="' + (x + 2) + '" y="66" width="' + (w - 4) + '" height="6" fill="var(--line)"/><rect x="' + (x + 2) + '" y="66" width="' + Math.round((w - 4) * [0.8, 0.55, 0.65, 0.3][i]) + '" height="6" fill="var(--ink)"/>';
    }).join('') + '<path d="M38 40h8M76 41h8M114 42h8" stroke="var(--ink)" stroke-width="2"/></svg>'
  };
  function renderFront() {
    S.view = 'front';
    setTopbar();
    var keep = S.wayIn ? '<p class="small soft">Your answers are kept: choose a card to go on.</p>' : '';
    app.innerHTML = '<div class="wrap front"><p class="front-lead">' + esc(M.engine.app.sentence) + '</p><h2 class="front-q">What do you want to solve?</h2>' + keep + '<div class="ways">' +
      M.ways_in.map(function (w) {
        var on = S.wayIn === w.id;
        return '<section class="way" data-way-card="' + esc(w.id) + '" aria-labelledby="way-t-' + esc(w.id) + '"' + (on ? ' aria-current="true"' : '') + '><div class="wayhead"><div><h3 class="t" id="way-t-' + esc(w.id) + '">' + esc(w.title) + '</h3>' +
          '<p class="s">' + esc(w.sentence) + '</p></div>' + (WAY_ART[w.id] || '') + '</div>' + (w.kinds_question ? frontKinds(Q[w.kinds_question], on) : '') +
          (w.covers.length ? '<p class="wayh" id="way-c-' + esc(w.id) + '">What it covers</p><ul class="waycovers" aria-labelledby="way-c-' + esc(w.id) + '">' + w.covers.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' : '') +
          '<p class="waygo"><button type="button" class="btn primary" data-way="' + esc(w.id) + '" aria-describedby="way-t-' + esc(w.id) + '">' + esc(w.button) + '</button>' +
          (w.kinds_question ? '<span class="small soft">Not sure of the kind? Start here and choose it in step 1.</span>' : '') + '</p></section>';
      }).join('') + '</div>' + frontExamples() + '</div>';
    renderDrawer();
    histSet({screen: 'front'}); schedulePersist();
    // the question takes the focus when the person came from another screen; on a fresh page the
    // focus stays at the page's start, so the first Tab reaches the skip link (SPEC28 5.4)
    var q = app.querySelector('.front-q'), here = document.activeElement && document.activeElement !== document.body;
    if (q) { q.setAttribute('tabindex', '-1'); if (here) { q.focus({preventScroll: true}); } }
    window.scrollTo(0, 0);
  }
  // the groups, order and words of the kind question itself; what stands in brackets goes on a
  // second, quieter line of the button
  // issue 101: the plant's own words for a kind ("line mark", "off-gauge") join that hint
  function kindHint(q, v) {
    var lab = q.choices.filter(function (c) { return c.value === v; })[0].label, cut = lab.indexOf(' ('), also = (q.choice_also || {})[v];
    var hint = [cut < 0 ? '' : lab.slice(cut + 2, -1), also || ''].filter(Boolean).join(', ');
    return {name: cut < 0 ? lab : lab.slice(0, cut), hint: hint ? '(' + hint + ')' : ''};
  }
  function frontKinds(q, on) {
    var k = val(q.id) || 'bands', given = on && S.touched[q.id];
    return '<div class="waykinds">' + q.choice_groups.map(function (g, i) {
      return '<h4 class="wayh" id="way-g-' + i + '">' + esc(g.title) + '</h4><div class="wayrow" role="group" aria-labelledby="way-g-' + i + '">' + g.values.map(function (v) {
        var w = kindHint(q, v);
        return '<button type="button" class="btn waykind" data-way-kind="' + esc(v) + '"' + (given && v === k ? ' aria-current="true"' : '') + '><span><span class="wk">' + esc(w.name) + '</span>' +
          (w.hint ? ' <span class="wkh">' + esc(w.hint) + '</span>' : '') + '</span></button>';
      }).join('') + '</div>';
    }).join('') + '</div>';
  }
  // interface review package 3 (finding 5): one line of links under the two cards, each opening
  // a worked example on its own way in (no third card)
  function frontExamples() {
    var ex = M.front_examples || [];
    if (!ex.length) { return ''; }
    // package 6 fix: each link carries its own separator (a "·" before it, drawn by the style
    // sheet); the separator of a link that starts a line falls in the clipped margin of the list,
    // so no line starts or ends with a dot however the line wraps
    return '<p class="front-ex"><span class="soft exlead">' + esc(M.front_examples_lead) + '</span> <span class="exlist"><span class="exrow">' + ex.map(function (x) {
      return '<span class="exitem"><button type="button" class="btn link exlink" data-example="' + esc(x.id) + '">' + esc(x.words) + '</button></span>';
    }).join('') + '</span></span></p>';
  }
  // the presets a way in offers: the typical mills on both, the worked examples of its own way,
  // and whatever starting point is chosen now (never dropped silently)
  function presetsOfWay() {
    return M.presets.concat(S.presetsExtra).filter(function (x) {
      return !x.way_in || x.way_in === way() || x.id === S.presetId;
    });
  }

  // ------------------------------------------------------------------ input view
  var STEP_SHORT = {see: 'See', rolling: 'Rolling', mill: 'Mill'};
  var FAULT_SHORT = {holes: 'holes', edge: 'edge faults', coil: 'a badly wound coil',      // issue 95 (ranks 2, 6 and 8)
    thickness: 'thickness that varies', scratch: 'scratches or rub marks', spots: 'spots, dirt or stains', wrinkle: 'wrinkles or creases',
    matt_side: 'the matt side of doubled foil', after_anneal: 'faults after annealing',
    stuck_laps: 'laps that stick before annealing'};
  // The strip seen from above runs up the page, as in the strip drawing below the cards: the same
  // "rolling direction" arrow (up) stands beside the strip in both direction cards, so the two
  // pictures differ only in the marks: lengthwise bars parallel to it, transverse lines across it.
  var PICK_DIR = '<g class="rolldir"><path d="M86 72V10M81 16l5-6 5 6"/>' +
    '<text x="91" y="38" font-size="14">rolling</text><text x="91" y="54" font-size="14">direction</text></g>';
  var PICK_STRIP = '<rect x="6" y="4" width="68" height="72" fill="var(--strip)" stroke="var(--strip-edge)"/>';
  var PICK_ART = {
    longitudinal: '<svg viewBox="0 0 160 80" aria-hidden="true">' + PICK_STRIP +
      '<rect x="18" y="4" width="6" height="72" fill="var(--ink)"/><rect x="42" y="4" width="6" height="72" fill="var(--ink)"/>' +
      '<rect x="58" y="4" width="4" height="72" fill="var(--ink)" opacity=".7"/>' + PICK_DIR + '</svg>',
    transverse: '<svg viewBox="0 0 160 80" aria-hidden="true">' + PICK_STRIP +
      [10, 22, 34, 46, 58, 70].map(function (y) { return '<rect x="6" y="' + (y - 1.5) + '" width="68" height="3" fill="var(--ink)"/>'; }).join('') +
      PICK_DIR + '</svg>',
    unsure: '<svg viewBox="0 0 160 80" aria-hidden="true"><rect x="6" y="10" width="148" height="60" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      '<text x="80" y="52" font-size="34" text-anchor="middle" class="softtext">?</text></svg>'
  };

  function pickCard(value, title, text, art) {
    var cur = val('orientation');
    var checked = value === 'unsure' ? (cur === null && S.touched.orientation) : cur === value;
    return '<label class="pick"><input type="radio" name="f-orientation" data-chip="orientation" data-v="' +
      esc(JSON.stringify(value === 'unsure' ? null : value)) + '"' + (checked ? ' checked' : '') + '>' + art +
      '<span class="t">' + esc(title) + '</span><span class="small soft">' + esc(text) + '</span></label>';
  }

  function groupBy(list) {
    var out = [], idx = {};
    list.forEach(function (q) {
      if (!(q.group in idx)) { idx[q.group] = out.length; out.push({group: q.group, qs: []}); }
      out[idx[q.group]].qs.push(q);
    });
    return out;
  }

  // issue 95 (ranks 2, 6 and 8): "What kind of fault is it?", ten answers under three small headings at
  // the top of step 1, one question (nothing chosen is bands, the band questions as before)
  function kindLine() {
    var q = Q.fault_kind, k = faultKind();
    return '<div class="q kindq" data-q="fault_kind" id="f-q-fault_kind"><span class="w" id="f-w-fault_kind">' + esc(q.wording) + '</span>' +
      '<fieldset class="chips"><legend class="sr">' + esc(q.wording) + '</legend>' + q.choice_groups.map(function (g) {
        return '<div class="kindgroup"><p class="kindhead" id="f-kg-' + esc(g.values[0]) + '">' + esc(g.title) + '</p><div class="kindrow" role="group" aria-labelledby="f-kg-' + esc(g.values[0]) + '">' + g.values.map(function (v) {                       // in the group's own order
        var c = q.choices.filter(function (x) { return x.value === v; })[0], i = q.choices.indexOf(c);
        var also = (q.choice_also || {})[c.value];                 // issue 101: the plant's words, on hover
        return '<label class="chip"' + (also ? ' title="' + esc(also.charAt(0).toUpperCase() + also.slice(1)) + '"' : '') + '><input type="radio" name="f-fault_kind" id="f-fault_kind-' + i + '" data-chip="fault_kind" data-v="' + esc(JSON.stringify(c.value === 'bands' ? null : c.value)) + '"' +
          (c.value === k ? ' checked' : '') + '>' + esc(c.label) + '</label>';
        }).join('') + '</div></div>';
      }).join('') + '</fieldset><div class="err" role="alert"></div></div>';
  }
  // issue 101: an answer that belongs to another kind's questions: one sentence and the way there
  function kindRoute(k, q) {
    var r = (Q.fault_kind.kind_routes || {})[k];
    if (!r || !r.when.some(function (w) { return w.question === q.id && val(q.id) === w.value; })) { return ''; }
    return '<p class="banner kindroute">' + esc(r.text) + ' <button type="button" class="btn" data-way-kind="' + esc(r.to) + '">' + esc(r.button) + '</button></p>';
  }
  // the questions of another kind of fault than bands, then "Before it started"
  function stepSeeKind(k) {
    var qs = M.questions.filter(function (q) { return obsVisible(q); });
    var own = qs.filter(function (q) { return q.group !== 'Before it started'; }), hist = qs.filter(function (q) { return q.group === 'Before it started'; });
    own.sort(function (a, b) { return (a.fault_order || {})[k] - (b.fault_order || {})[k]; });      // the kind's own order
    var h = '<h3>Questions about ' + esc(FAULT_SHORT[k] || k) + '</h3><p class="howto">A few questions; the result lists the published causes they fit.</p>' + own.map(function (q) { return renderQ(q) + kindRoute(k, q); }).join('');
    if (hist.length) {
      h += '<details class="more" data-more="see"' + (S.openMore && S.openMore.see ? ' open' : '') + '><summary>Before it started (' + hist.length + ' more observations)</summary>' +
        hist.map(function (q) { return renderQ(q); }).join('') + '</details>';
    }
    return h;
  }

  function stepSee() {
    var o = val('orientation');
    var fk = faultKind();
    var h = '<h2>1. What do you see?</h2><p class="howto">' + (fk === 'bands' ? 'Start with the direction of the marks. ' : '') + 'Answer what you know; ' +
      '"Don\'t know" is always fine and never counts against a cause.</p>';
    return h + m3dqSlot('see') + stepSeeQs(o, fk) + m3dMillEnd();      // issue 97: the slot and its end only with the 3D view on
  }
  function stepSeeQs(o, fk) {
    var h = sheetLine();                  // SPEC28 package 7b: the first step of the way in
    h += kindLine();
    if (fk !== 'bands') { return h + stepSeeKind(fk); }
    h += '<div class="picks" role="radiogroup" aria-label="Which way do the marks run?">' +
      pickCard('longitudinal', 'Stripes along the strip', 'Lengthwise bands at fixed places across the width', PICK_ART.longitudinal) +
      pickCard('transverse', 'Marks across the strip', 'Lines across the width, repeating along the strip', PICK_ART.transverse) +
      pickCard('unsure', 'Not sure', 'You will see the questions for both kinds', PICK_ART.unsure) + '</div>';
    var others = Q.orientation.choices.filter(function (c) { return ['diagonal', 'chevron', 'irregular'].indexOf(c.value) >= 0; });
    h += '<div class="q" data-q="orientation" id="f-q-orientation"><span class="w">Other shapes of mark across the strip</span>' +
      chipGroup(Q.orientation, FORM, others, ['diagonal', 'chevron', 'irregular'].indexOf(o) >= 0 ? o : '__', null) +
      '<div class="err" role="alert"></div></div>';
    var f = family();
    if (f === null && !S.touched.orientation) {
      h += '<p class="banner">Pick one of the pictures above to see the few questions that matter most for that kind of mark.</p>';
      return h;
    }
    var first = M.questions.filter(function (q) { return obsVisible(q, true); });
    h += '<h3>Ask first</h3><p class="howto">These observations separate the causes best' + (f ? ' for ' + (f === 'lengthwise' ? 'stripes along the strip' : 'marks across the strip') : '') + '.</p>';
    h += first.map(function (q) { return renderQ(q); }).join('');
    var rest = M.questions.filter(function (q) { return obsVisible(q, false); });
    if (rest.length) {
      // issue 95: a group of its own ("Before it started", at the end) under its sub-heading
      var grp = 'More details';
      h += '<details class="more" data-more="see"' + (S.openMore && S.openMore.see ? ' open' : '') + '><summary>More details (' + rest.length + ' more observations)</summary>' +
        rest.map(function (q) {
          var head = q.group !== grp && q.group !== 'More details' ? '<p class="subhead">' + esc(q.group) + '</p>' : '';
          grp = q.group;
          return head + renderQ(q);
        }).join('') + '</details>';
    }
    return h;
  }

  function productBlock() {
    var q = Q.product, v = val('product');
    var help = isSetup() ? M.setup_words.product_help : q.help;
    var need = isSetup() && !v ? '<span class="need' + (quietErr('product') ? ' quiet' : '') + '">needed</span>' : '';
    var h = '<div class="q" data-q="product" id="f-q-product"><label class="w" for="prod-filter">' + esc(qWord(q)) + need + '</label>' +
      helpHtml(q, 'f', help, qMore(q)) + '<div class="notice-slot" data-notice="product">' + noticeHtml('product') + '</div><div class="numrow"><input type="search" id="prod-filter" class="prodsearch" placeholder="Search products, for example battery" value="' +
      esc(S.prodFilter || '') + '" aria-controls="f-in-product"></div><div class="numrow" style="margin-top:.4rem"><select id="f-in-product" data-select="product"><option value="null">Not chosen</option>';
    var filt = (S.prodFilter || '').toLowerCase();
    M.products.forEach(function (g) {
      var items = g.products.filter(function (p) { return !filt || (p.name + ' ' + g.label).toLowerCase().indexOf(filt) >= 0 || p.id === v; });
      if (!items.length) { return; }
      h += '<optgroup label="' + esc(g.label) + '">' + items.map(function (p) {
        return '<option value="' + esc(JSON.stringify(p.id)) + '"' + (p.id === v ? ' selected' : '') + '>' + esc(p.name) + '</option>';
      }).join('') + '</optgroup>';
    });
    h += '</select><button type="button" class="btn" data-defaults="1"' + (v ? '' : ' disabled') + '>Fill in typical values for this product</button></div>';
    if (S.productInfo) { h += '<div class="banner small" role="status">' + S.productInfo + '</div>'; }
    return h + '<div class="err" role="alert">' + esc(shownErr('product')) + '</div></div>';
  }

  // the last pass, one sheet or a double pass: asked beside the gauges, for every product. The
  // words, the kind the checks take and the gauges come from band_plain.last_pass_model
  function lastPassDrawing(m) {
    var two = m.kind === 'doubled', c = 'class="lp-roll"';
    var strip = two ? '<path class="lp-a" d="M8 51.5H112"/><path class="lp-b" d="M8 56.5H112"/>' : '<path class="lp-a" d="M8 54H112"/>';
    return '<svg class="lpsvg" viewBox="0 0 120 108" width="120" height="108" aria-hidden="true"><circle cx="60" cy="25" r="' + (two ? 23.5 : 26) + '" ' + c + '/><circle cx="60" cy="83" r="' + (two ? 23.5 : 26) + '" ' + c + '/>' + strip + '</svg>';
  }
  VIEWS.lastpass = function () {
    var m = model().last_pass;
    if (!m) { return ''; }
    var auto = S.answers.origins.doubled === 'gauge';
    return staleNote() + '<div class="lastpass ' + esc(m.state) + '">' + (m.kind === 'not_known' ? '' : lastPassDrawing(m)) + '<div><p class="lpline"><b>' + esc(m.line) + '</b>' + (auto ? ' <span class="badge fromprod">from the gauge</span>' : '') + '</p>' +
      (m.note ? '<p class="small">' + esc(m.note) + '</p>' : '') +
      (['estimated', 'measured'].indexOf(S.answers.origins.doubled) >= 0 ? '<p class="small"><button type="button" class="btn link" data-prov-reset="doubled">Take back my choice</button></p>' : '') + '</div></div>';
  };
  // the chips show the kind the checks take where the person has not answered (the product's)
  function paintLastPass() {
    var m = model().last_pass, v = val('doubled');
    if (!m || v === true || v === false) { return; }
    app.querySelectorAll('.lastpass-q [data-chip="doubled"]').forEach(function (n) {
      n.checked = m.kind === (n.getAttribute('data-v') === 'true' ? 'doubled' : 'single_sheet');
    });
  }
  function lastPassHtml() {
    var q = Q.doubled;
    if (!q || !visible(q)) { return ''; }
    return '<h3>' + esc(M.last_pass.title) + '</h3><div class="q lastpass-q" id="f-q-doubled" data-q="doubled"><p class="w" id="f-l-doubled">' + esc(qWord(q)) + '</p>' +
      helpHtml(q, 'f', qHelp(q), qMore(q)) + chipGroup(q, FORM, M.last_pass.choices, val('doubled'), null) +
      '<div class="notice-slot" data-notice="doubled">' + noticeHtml('doubled') + '</div><div data-view="lastpass">' + VIEWS.lastpass() + '</div>' +
      '<div class="err" role="alert">' + esc(shownErr('doubled')) + '</div></div>';
  }

  function stepRolling() {
    var n = stepIds().indexOf('rolling') + 1;
    var h = '<h2>' + n + '. What are you rolling?</h2>';
    var passQs = qsHtml(['entry_gauge', 'exit_gauge', 'strip_width', 'exit_speed'].filter(function (id) { return shown(Q[id]); }).map(function (id) { return Q[id]; }));
    if (isSetup()) {
      // SPEC24 package 10: the route (the passes in rolling order) and the product, required;
      // finding 9: the one required answer first, so that a phone does not hide it below the route
      h += '<p class="howto">The product, the passes of the route that make it and the pass the tool computes in full. Values you do not change stay at the starting point\'s typical values.</p>' + m3dqSlot('rolling');
      h += sheetLine();                   // SPEC28 package 7b: the first step of the way in
      h += productBlock();
      // SPEC27 package 7: where the passes come from, above the route ("Propose passes for me")
      h += '<h3>The route</h3>' + recipeChoiceHtml() + renderQ(Q.route, SETUP_FORM) + '<div data-view="route">' + routeView() + '</div>' + lastPassHtml();
      h += '<h3>' + esc(M.setup_words.pass_heading) + '</h3><p class="howto">' + esc(M.setup_words.pass_howto) + '</p>' + passQs;
      h += '<h3>Alloy and temper</h3>' + ['alloy', 'temper'].map(function (id) { return renderQ(Q[id]); }).join('');
      h += setupGroupArea();
    } else {
      h += '<p class="howto">The product and the pass where the bands show. Values you do not change stay at the starting point\'s typical values.</p>' + m3dqSlot('rolling');
      h += productBlock();
      h += '<h3>The pass where the bands show</h3>' + passQs + lastPassHtml();
      h += '<h3>Alloy and temper</h3>' + ['alloy', 'temper'].map(function (id) { return renderQ(Q[id]); }).join('');
      h += '<h3>The route</h3>' + renderQ(Q.route) + '<div data-view="route">' + routeView() + '</div>';
    }
    var rest = M.questions.filter(function (q) {
      return q.step === 'rolling' && !q.ask_first && !q.addon_group && ['product', 'alloy', 'temper', 'route', 'doubled'].indexOf(q.id) < 0 && visible(q);
    });
    h += moreGroups('rolling', rest);       // package 4: each sub-group its own fold
    return h + m3dMillEnd();
  }

  function stepMill() {
    var p = preset();
    var h = '<h2>' + (stepIds().indexOf('mill') + 1) + '. Your mill</h2><p class="howto">Replace the values that matter most with your own and say where each comes from.</p>';
    h += m3dMillSlot();                   // issue 97: the mill in 3D, only with the 3D view on
    // interface review package 3 (finding 5): the starting point is one line with a select; the
    // worked examples and "Open a case file" stay in it
    h += '<div class="startline"><label for="f-preset" class="w">Start from:</label> ' + presetSelect() +
      '<input type="file" id="casefile" class="hidden" accept=".json,application/json" tabindex="-1" aria-hidden="true"></div>';
    if (S.banner && S.bannerSpot === 'mill') { h += '<p class="banner" role="status" id="loaded-here">' + esc(S.banner) + '</p>'; }
    if (!M.worked_examples_available) { h += '<p class="small soft">Worked examples are not available in this installation (they come with the source folder).</p>'; }
    if (p.generated_by_model && !(S.banner && S.bannerSpot === 'mill')) { h += '<p class="banner">Worked example: its observations were generated by the model, not seen on a plant.</p>'; }
    if (p.kind === 'run') { h += '<p class="banner" role="status"><strong>Starting point: ' + esc(p.label) + '.</strong> Values you do not change stay as they were in that run.</p>'; }
    h += '<div class="q" data-q="own_mill"><label class="chip"><input type="checkbox" id="ownmill"' + (S.answers.own_mill ? ' checked' : '') +
      '> These are my mill\'s real values</label><p class="help">Tick this only when the mill values below are your mill\'s. Without it the trust level stays low.</p></div>';
    h += '<h3>The key mill values</h3>';
    h += qsHtml(M.questions.filter(function (q) { return q.step === 'mill' && q.ask_first && q.kind !== 'nozzles' && shown(q); }));
    // finding 9: a set-up check has no bands; the spray header stays reachable, folded closed
    if (isSetup()) {
      h += '<details class="more" data-more="spray"' + (S.openMore && S.openMore.spray ? ' open' : '') + '><summary>Spray header</summary>' + typicalHeaderLink() + renderQ(Q.nozzle_levels) + '</details>';
    } else {
      h += '<h3>Spray header</h3>' + typicalHeaderLink() + renderQ(Q.nozzle_levels);
    }
    var rest = M.questions.filter(function (q) { return q.step === 'mill' && !q.ask_first && !q.addon_group && visible(q); });
    h += moreGroups('mill', rest);          // package 4: each sub-group its own fold
    if (isSetup()) { h += setupMillFolds(); }       // SPEC25 package 9: own folds, set-up path only
    if (isSetup()) { h += recipeFoldHtml('recipe_values'); }   // SPEC27 package 7: "Your recipe values"
    h += addonArea();
    h += '<div class="q"><label class="w" for="casename">Name for this case</label><input type="text" class="wide" id="casename" value="' + esc(S.answers.name || '') +
      '" placeholder="for example coil 4711, stand 2" style="padding:.4rem;border:1px solid var(--line);border-radius:5px;width:min(26rem,100%)"></div>';
    h += m3dMillEnd();
    return h;
  }

  function presetSelect() {
    var groups = [['mill', 'Typical mills'], ['example', 'Worked examples'], ['run', 'Earlier run'], ['file', 'Case file']];
    var list = presetsOfWay();
    function name(x) { return x.label.charAt(0).toUpperCase() + x.label.slice(1); }
    return '<select id="f-preset" data-preset-select="1">' + groups.map(function (g) {
      var items = list.filter(function (x) { return x.kind === g[0]; });
      return items.length ? '<optgroup label="' + g[1] + '">' + items.map(function (x) {
        return '<option value="' + esc(x.id) + '"' + (x.id === S.presetId ? ' selected' : '') + '>' + esc(name(x)) + '</option>';
      }).join('') + '</optgroup>' : '';
    }).join('') + '<option value="__file">Open a case file…</option></select>';
  }
  // the side panel states what the tool has, from the built case (the drawing model)
  function sideText() {
    var sd = model().side, parts = [];
    if (isSetup()) { return setupSideText(sd); }
    var o = sd.orientation, f = o === 'longitudinal' ? 'lengthwise' : o ? 'transverse' : null;
    var fk = faultKind();
    if (fk !== 'bands') {                 // issue 95 (rank 2)
      var kl = Q.fault_kind.choices.filter(function (c) { return c.value === fk; })[0];
      parts.push((kl ? kl.label : fk) + '.');
    } else if (f === 'lengthwise') {
      var n = sd.band_count, c = sd.continuity;
      var cw = {continuous: 'always there', intermittent: 'come and go', both: 'some always there, some come and go'}[c];
      parts.push('Lengthwise bands' + (n ? ' at ' + n + ' position' + (n > 1 ? 's' : '') : '') + (cw ? ', ' + cw : '') + '.');
    } else if (f === 'transverse') {
      var po = val('pitch_observations');
      parts.push((o === 'transverse' ? 'Marks across the strip' : 'Marks: ' + o) + (Array.isArray(po) && po.length ? ', spacing measured at ' + po.length + ' speed' + (po.length > 1 ? 's' : '') : '') + '.');
    } else {
      parts.push('Direction of the marks: not given yet.');
    }
    var g = sd.exit_gauge, sp = sd.exit_speed, prod = sd.product;
    var pname = '';
    if (prod) { M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === prod) { pname = sentenceName(p.name); } }); }); }
    parts.push((isNum(g) ? (g < 1000 ? sig(g, 3) + ' µm' : sig(g / 1000, 3) + ' mm') + ' ' : '') + (pname || 'strip') + (isNum(sp) ? ' at ' + sig(sp, 3) + ' m/min' : '') + '.');
    var rt = model().route;
    if (rt && (rt.logged_force || rt.estimated)) { parts.push('Route: ' + rt.rows.length + ' pass' + (rt.rows.length > 1 ? 'es' : '') + routeCounts(rt) + '.'); }
    if (rt && rt.extra_time) { parts.push(rt.extra_time); }
    var oc = {measured: sd.measured, estimated: sd.estimated};
    parts.push((sd.starting_point || preset().label) + (oc.measured || oc.estimated ? ', ' + oc.measured + ' value' + (oc.measured === 1 ? '' : 's') + ' measured, ' + oc.estimated + ' estimated' : ', no values of your own yet') +
      (sd.own_mill ? ' (marked as your mill)' : '') + '.');
    return parts;
  }

  function sentenceName(name) {
    // a product name inside a sentence: an ordinary first word in lower case, a name such as
    // "Li-ion" or an abbreviation such as "HVAC" as written
    return name.replace(/^([A-Z])([a-z]+)(?=[\s,]|$)/, function (m, a, b) { return a.toLowerCase() + b; });
  }

  function updateSide() {
    var box = document.getElementById('side');
    if (!box) { return; }
    var a = askFirstUnknown(), fk = faultKind();
    if (fk !== 'bands') { a = kindUnknown(); }      // issue 95 (rank 2): the kind's own questions
    var askLine = !isSetup() && fk !== 'bands' ? '<p><strong class="num">' + a.unknown + '</strong> of ' + a.total + ' questions about ' + esc(FAULT_SHORT[fk] || fk) + ' still unknown.</p>' : isSetup() ? '<p>' + (val('product') ? 'Product chosen: the limits come from it.' : '<strong class="need' + (quietErr('product') ? ' quiet' : '') + '">Choose the product</strong> under "What are you rolling?": the limits come from it.') + '</p>' :
      '<p><strong class="num">' + a.unknown + '</strong> of ' + a.total + ' "ask first" questions still unknown.</p>';
    var st = S.generalError ? '<p class="err" role="alert">' + esc(S.generalError) + '</p>' :
      shownErrIds().length ? '<p class="err" role="alert">One answer needs a look: ' + esc(shownErrIds().map(function (k) { return Q[k] ? qWord(Q[k]) : k; }).join(', ')) + '</p>' :
      // issue 100: an unanswered question the check needs is named here, not "no problems"
      isSetup() && S.check && S.notices && S.notices.doubled ? '<p class="small"><button type="button" class="btn link errlink" data-goto="doubled">' + esc(S.notices.doubled.text) + '</button></p>' :
      S.check ? '<p class="small">No problems found.</p>' :
      // the check waits for the product: said above ("Choose the product"), nothing is running
      checkHeld() ? '' : '<p class="small soft">Checking the inputs…</p>';
    // interface review A2: the summary is from before the answer that is not accepted
    box.innerHTML = '<h2>What the tool has so far</h2>' + (staleShown() ? '<p class="small soft">' + (shownErrIds().length ? 'Before the answer marked in red:' : 'Before the problem shown below:') + '</p>' : '') + '<ul>' + sideText().concat((model().last_pass || {}).side || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      askLine + st;
    var rb = document.getElementById('runmsg');
    if (rb) {
      var bad = S.generalError || shownErrIds().length, firstBad = shownErrIds().filter(function (k) { return Q[k]; })[0];
      rb.className = 'msg' + (bad ? ' err' : '');
      // interface review D2: the message leads to the answer marked in red
      if (bad && firstBad) { rb.innerHTML = '<button type="button" class="btn link errlink" data-goto="' + esc(firstBad) + '">Fix the answer marked in red</button> before running.'; }
      else rb.textContent = bad ? 'Fix the answer marked in red before running.' : isSetup() ? (val('product') ? 'Ready.' + alongReadyLine() + recipeReadyLine() : 'Choose the product to check the set-up.') :
        (a.unknown ? a.unknown + (fk !== 'bands' ? ' questions' : ' "ask first" questions') + ' unknown: you can run now and add them later.' : 'Ready to run.');
    }
    markStepErrors(); paintGroupStates(); paintLastPass();
  }
  // interface review D2: a step with an answer marked in red carries a red mark on its button
  function markStepErrors() {
    var bad = {};
    shownErrIds().forEach(function (k) { if (Q[k]) { bad[stepOf(k)] = true; } });
    app.querySelectorAll('.progress li[data-stepid]').forEach(function (li) {
      var on = !!bad[li.getAttribute('data-stepid')];
      li.classList.toggle('bad', on);
      var m = li.querySelector('.stepbad'); if (m) { m.hidden = !on; }
    });
  }

  function renderInput() {
    var ids = stepIds();
    if (ids.indexOf(S.step) < 0) { S.step = ids[0]; }
    var i = ids.indexOf(S.step);
    var steps = ids.map(function (id) { return M.steps.filter(function (s) { return s.id === id; })[0]; });
    setTopbar();
    var prog = '<ol class="progress">' + steps.map(function (s, k) {
      return '<li data-stepid="' + s.id + '" class="' + (k < i ? 'done' : k === i ? 'current' : '') + '"><button type="button" data-step="' + s.id + '"' +
        (k === i ? ' aria-current="step"' : '') + '><span class="n">' + (k + 1) + '.</span><span class="lab">' + esc(s.label) + '</span><span class="short" aria-hidden="true">' + STEP_SHORT[s.id] + '</span>' +
        '<span class="stepbad" hidden><span aria-hidden="true">!</span><span class="sr"> (an answer here is marked in red)</span></span></button></li>';
    }).join('') + '</ol>';
    S.provSaid = false; S.grpQs = {};
    var stepHtml = S.step === 'see' ? stepSee() : S.step === 'rolling' ? stepRolling() : stepMill();
    var nav = '<div class="numrow noprint" style="justify-content:space-between;margin-top:1rem">' +
      (i > 0 ? '<button type="button" class="btn" data-step="' + ids[i - 1] + '">Back: ' + esc(steps[i - 1].label) + '</button>' : '<span></span>') +
      (i < ids.length - 1 ? '<button type="button" class="btn" data-step="' + ids[i + 1] + '">Next: ' + esc(steps[i + 1].label) + '</button>' : '') + '</div>';
    // finding 10: the notice of a reopened run leads back to its result without running again
    var ban = S.banner && !(S.bannerSpot === 'mill' && S.step === 'mill') ? '<p class="banner" role="status">' + esc(S.banner) +
      // package 3 fix: while that run is still going the button leads back to the run
      (S.bannerBack && S.bannerBack.text === S.banner ? ' <button type="button" class="btn backres" data-open-run="' + esc(S.bannerBack.id) + '"' + (S.active[S.bannerBack.id] ? '>Back to the run</button>' : '>Back to the result</button>') : '') + '</p>' : '';
    var wayName = M.ways_in.filter(function (w) { return w.id === way(); })[0];
    var front = '<p class="wayline noprint"><span class="small soft">' + esc(wayName ? wayName.title : '') + '</span> <button type="button" class="btn link" data-front="1">Change what you want to solve</button></p>';
    app.innerHTML = '<div class="wrap">' + front + prog + ban + '<div class="inputgrid"><section class="card" aria-label="' + esc(steps[i].label) + '">' + sheetNoteHtml() + stepHtml + nav +
      '</section><aside class="sidepanel"><div class="card" id="side" aria-live="polite"></div>' +
      '<p class="screening-note">' + (isSetup() ? esc(M.setup_words.side_note) : faultKind() !== 'bands' ? 'The result will be a list from published rules, not a model and not a finding.' : 'The result will be a shortlist from a screening model that has not been compared with plant data.') + '</p></aside></div></div>' +
      '<div class="runbar"><div class="seg" role="radiogroup" aria-label="Kind of run">' +
      ['quick', 'detailed'].map(function (p) {
        return '<label title="' + esc(M.profiles[p].description) + '"><input type="radio" name="profile" data-profile="' + p + '"' + (S.profile === p ? ' checked' : '') + '>' + esc(M.profiles[p].label) + '</label>';
      }).join('') + '</div>' + setupViewPick() +
      // interface review A11: until the last step "Next: ..." is the main action; running stays
      // available as the second button
      (i < ids.length - 1 ? '<button type="button" class="btn primary nextbtn" data-step="' + ids[i + 1] + '"><span class="nx-long">Next: ' + esc(steps[i + 1].label) + '</span><span class="nx-short">Next: ' + STEP_SHORT[ids[i + 1]] + '</span></button>' : '') +
      '<button type="button" class="btn' + (i < ids.length - 1 ? '' : ' primary') + '" id="runbtn" data-run="1"' + (S.starting ? ' disabled' : '') + '>' + (i < ids.length - 1 ? '<span class="nx-long">' : '') + (isSetup() ? esc(M.setup_words.run_label) : 'Run the screening') + (i < ids.length - 1 ? '</span><span class="nx-short">Run</span>' : '') + '</button><span id="runmsg" class="msg" aria-live="polite"></span></div>';
    updateSide();
    if (fitDrawings()) { refreshViews(true); }
  }
  // ------------------------------------------------------------------ running view
  // interface review package 3 (finding 4): the expected time from the app's own records of
  // earlier runs (sent by the server), a bar of the time gone against it that never fills before
  // the run ends, what a quick run leaves out behind one fold; the steps
  // of the run only with the 3D view on (06o_mill3d_run.js)
  // what a run that comes from another is: the same inputs run again ('rerun'), the answers
  // updated from "What to check next" ('update'), a what-if tried beside a result ('what_if') or
  // the second step of a set-up check ('sensitivity'); '' for a run of its own. The server says
  // so (change_kind); a run stored before that is read from its changes and name.
  function changeKind(run) {
    if (run.kind === 'sensitivity') { return 'sensitivity'; }
    if (run.change_kind) { return run.change_kind; }
    var ch = run.changes || [];
    if (ch.length === 1 && / of the same inputs$/.test(ch[0])) { return 'rerun'; }
    if (/ \(updated\)$/.test(run.name || '')) { return 'update'; }
    return ch.length ? 'what_if' : '';
  }
  // the waiting view's line: "Detailed run of the same inputs.", "Quick run of your updated
  // answers (…).", "Quick run of a what-if (…)."
  function runKindLine(run, prof) {
    var k = changeKind(run), ch = esc((run.changes || []).join(', '));
    if (k === 'rerun') { return esc(prof.label) + ' run of the same inputs.'; }
    if (k === 'update') { return esc(prof.label) + ' run of your updated answers' + (ch ? ' (' + ch + ')' : '') + '.'; }
    if (k === 'what_if') { return esc(prof.label) + ' run of a what-if (' + ch + ').'; }
    return esc(prof.label) + ' run.';
  }
  function renderRunning(st) {
    var run = st.run;
    var prof = M.profiles[run.profile] || {label: run.profile, left_out: []};
    var queued = run.status === 'queued';
    var setup = run.way_in === 'setup', sens = run.kind === 'sensitivity';
    var title = queued ? 'Waiting to start' : sens ? 'Computing what moves it' : setup ? 'Checking the set-up' : 'Running the screening';
    var what = sens ? '' : setup ? 'Each pass is worked out on its own, up to four at a time.' : '';
    app.innerHTML = '<div class="wrap"><section class="card running' + m3dwClass(st) + '">' + m3dwOpen(st) + '<div class="runhead"><div class="spinner" aria-hidden="true"></div><div>' +
      '<h2 id="run-title">' + title + '</h2><p class="soft">' + (sens ? esc(prof.label) + ' run.' : runKindLine(run, prof)) +
      '<span id="run-queue">' + (queued && st.queue_position ? ' Place in the queue: ' + st.queue_position + '.' : '') + '</span></p></div></div>' +
      '<p class="elapsed num" id="elapsed">0 s</p><p class="connline" id="run-conn" role="status" hidden></p>' +
      '<div class="waitbar" id="waitbar" hidden><div class="wb-fill" id="wb-fill"></div></div>' +
      '<p class="wb-text" id="wb-text"></p><p class="sr" id="wb-live" aria-live="polite"></p>' +
      (!setup ? leftOutLine(run, prof, setup) : '') +
      (what ? '<p class="small soft">' + what + '</p>' : '') +
      (sens && run.estimate && run.estimate.text ? '<details class="lofold small"><summary>How it is computed</summary><p>' + esc(run.estimate.text) + '</p></details>' : '') +
      '<p class="small soft">You can leave this page: "Previous runs" shows when it is done.</p>' +
      '<div class="takeaway">' + (queued ? '<button type="button" class="btn" data-cancel="' + run.id + '">Cancel this run</button>' : '') +
      (sens && run.base_run_id && !run.base_deleted ? '<button type="button" class="btn" data-open-run="' + esc(run.base_run_id) + '">Back to the table</button>' : '') +
      '<button type="button" class="btn" data-back-input="1">Back to the answers</button></div>' + m3dwClose(st) + '</section></div>';
    updateRunning(st);
  }
  // each poll: the seconds, the bar and its line; the bar holds short of full past the estimate
  function updateRunning(st) {
    var run = st.run, est = st.estimate || {}, el_ = isNum(run.elapsed_s) ? run.elapsed_s : 0;
    var e = document.getElementById('elapsed'); if (!e) { return; }
    var rs = runSeconds(run.id);                       // the same clock as the mark (package 3 fix)
    e.textContent = (rs === null ? Math.round(el_) : rs) + ' s';
    var bar = document.getElementById('waitbar'), fill = document.getElementById('wb-fill'), tx = document.getElementById('wb-text');
    var q = document.getElementById('run-queue'), queued = run.status === 'queued';
    if (q) { q.textContent = queued && st.queue_position ? ' Place in the queue: ' + st.queue_position + '.' : ''; }
    var full = isNum(est.full_s) && est.full_s > 0 ? est.full_s : null;
    var late = !!full && !queued && el_ > full;
    bar.hidden = !full;
    if (full) {
      var f = queued ? 0 : Math.min(el_ / full, 1) * 0.94;     // never full while it runs
      fill.style.width = (f * 100).toFixed(1) + '%';
      bar.classList.toggle('late', late);
    }
    var text = (est.text || '') + (late && est.late ? ' ' + est.late + ' Keep waiting, or go back to the answers.' : '');
    if (tx.textContent !== text) { tx.textContent = text; }
    var live = document.getElementById('wb-live'), say = queued ? 'Waiting to start.' : late ? (est.late || '') : 'Running.';
    if (live && live.getAttribute('data-say') !== say) { live.setAttribute('data-say', say); live.textContent = say; }
    var t = document.getElementById('run-title');
    if (t && !queued && t.textContent === 'Waiting to start') { t.textContent = run.kind === 'sensitivity' ? 'Computing what moves it' : run.way_in === 'setup' ? 'Checking the set-up' : 'Running the screening'; }
    m3dwTick(st);                         // issue 97: the steps and the mill running, only with the 3D view on
  }

  // the count of what a quick run leaves out: the run's own list when the server sent it (the
  // same rule the run applies, so the result shows the same count), else "up to" the profile's
  function leftOutLine(run, prof, setup) {
    var own = Array.isArray(run.left_out), all = (prof.left_out || []).filter(function (x) { return setup || x.indexOf('sensitivity run of the set-up check') < 0; });
    var list = own ? run.left_out : all, n = list.length;
    if (!n) { return ''; }
    return '<details class="lofold small"><summary>A quick run leaves out ' + (own ? n + (n === 1 ? ' part of this case: what it is' : ' parts of this case: what they are') : 'up to ' + n + ' parts: what they are') + '</summary><ul>' +
      list.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>';
  }

  // SPEC28 7.8, 7.9: in the installed program an error text that names the log has the button
  // that opens the log folder (the app opens it; the page sends only the word "logs")
  function logButton(text) {
    return M.desktop && /"Open the log folder"/.test(text || '') ? '<button type="button" class="btn" data-open-folder="logs">Open the log folder</button> ' : '';
  }
  function renderFailed(st) {
    var run = st.run, e = run.error || {text: 'The run did not finish. Run the same inputs again.'};
    var q = e.question && Q[e.question];
    var title = run.status === 'cancelled' ? 'This run was cancelled' : run.status === 'interrupted' ? 'This run was interrupted' : run.way_in === 'setup' ? 'The set-up could not be checked' : 'The screening could not be run';
    var calm = run.status === 'cancelled' || run.status === 'interrupted';
    app.innerHTML = '<div class="wrap"><section class="card ' + (calm ? 'banner' : 'errorbox') + '" role="' + (calm ? 'status' : 'alert') + '"><h2>' + title + '</h2><p>' + esc(e.text || '') + '</p>' +
      (q ? '<p>The answer to look at: <strong>' + esc(qWord(q)) + '</strong>.</p><button type="button" class="btn primary" data-goto="' + q.id + '">Go to this question</button> ' : '') +
      logButton(e.text) + '<button type="button" class="btn" data-back-input="1">Back to the answers</button> ' +
      '<button type="button" class="btn" data-rerun="' + run.id + '" data-profile="' + run.profile + '">Run the same inputs again</button></section></div>';
  }

  // ------------------------------------------------------------------ result view
  var SCLASS = {CONSISTENT_LEADING: 's-best', CONSISTENT: 's-fits', WEAKENED: 's-weak', NOT_ASSESSABLE: 's-none', CONTRADICTED: 's-no'};
  var SICON = {CONSISTENT_LEADING: '★', CONSISTENT: '✓', WEAKENED: '▽', NOT_ASSESSABLE: '?', CONTRADICTED: '✕'};

  function standWords(c) {
    return '<span class="stand ' + SCLASS[c.standing] + '"><span aria-hidden="true">' + SICON[c.standing] + '</span>' + esc(c.standing_words) + '</span>';
  }

  function barsHtml(sum, ids, opts) {
    opts = opts || {};
    var by = {}, old = {};
    sum.causes.forEach(function (c) { by[c.id] = c; });
    if (opts.old) { opts.old.causes.forEach(function (c) { old[c.id] = c; }); }
    var scores = [0, 1];
    ids.forEach(function (id) { if (by[id]) { scores.push(by[id].score); } if (old[id]) { scores.push(old[id].score); } });
    var lo = Math.min.apply(null, scores), hi = Math.max.apply(null, scores);
    var span = hi - lo, z = (0 - lo) / span * 100;
    function pos(sc) { var a = (Math.min(sc, 0) - lo) / span * 100, b = (Math.max(sc, 0) - lo) / span * 100; return {left: a, width: Math.max(b - a, 0.6)}; }
    var h = '<div class="axis" aria-hidden="true"><span></span><span></span><span class="ax"><span>' + (lo < 0 ? '← does not fit (' + lo + ')' : '0') + '</span><span>fits (' + hi + ') →</span></span><span>score</span></div>';
    h += '<div class="bars" role="list">';
    ids.forEach(function (id) {
      var c = by[id];
      if (!c) { return; }
      var start = opts.old && old[id] ? pos(old[id].score) : pos(c.score);
      var end = pos(c.score);
      var oldMark = opts.old && old[id] && old[id].score !== c.score ? '<span class="old" style="left:' + pos(old[id].score).left + '%;width:' + pos(old[id].score).width + '%" title="before"></span>' : '';
      var label = c.name + ': ' + c.standing_words + ', score ' + c.score + (opts.old && old[id] && old[id].score !== c.score ? ' (before ' + old[id].score + ')' : '');
      var prHide = (c.standing === 'CONTRADICTED' || c.standing === 'NOT_ASSESSABLE') ? ' class="pr-hide"' : '';
      h += '<div role="listitem"' + prHide + '><button type="button" class="bar' + (opts.old && old[id] && (old[id].score !== c.score || old[id].standing !== c.standing) ? ' changed' : '') + '" data-cause="' + id + '" aria-expanded="' + (S.openCause === id && !opts.compact ? 'true' : 'false') + '" aria-label="' + esc(label) + '"' + (opts.compact ? ' tabindex="-1"' : '') + '>' +
        '<span class="pic">' + picto(c.pictogram) + '</span><span class="nm"><b>' + esc(c.name) + '</b>' + standWords(c) + '</span>' +
        '<span class="track"><span class="zero" style="left:' + z + '%"></span>' + oldMark +
        '<span class="fill ' + SCLASS[c.standing] + '" data-left="' + end.left + '" data-width="' + end.width + '" style="left:' + start.left + '%;width:' + start.width + '%"></span></span>' +
        '<span class="score num">' + c.score + (opts.old && old[id] && old[id].score !== c.score ? '<br><span class="small soft">was ' + old[id].score + '</span>' : '') + '</span></button>';
      // issue 100: why it is listed before a cause with the same score; not in another order
      if (c.tie_break_words && !opts.compact && !opts.reordered) { h += '<p class="small soft tiebreak">' + esc(c.tie_break_words) + '</p>'; }
      if (!opts.compact) { h += alsoCalled(c); }
      if (S.openCause === id && !opts.compact) { h += causeDetail(c); }
      h += '</div>';
    });
    return h + '</div>';
  }

  // interface review A7: the first three lines open, the rest under one fold; a partial answer
  // counted as a match says why (why_words, from the plain layer)
  function evidList(items, empty, more) {
    if (!items.length) { return '<p class="empty">' + esc(empty) + '</p>'; }
    function li(e) {
      var good = e.verdict === 'SUPPORTS';
      return '<li><span class="vw ' + (good ? 'ok' : 'no') + '"><span aria-hidden="true">' + (good ? '✓' : '✕') + '</span> ' + esc(e.verdict_words) +
        '</span> <span class="w">(' + esc(e.weight_words) + ')</span>: <span class="lab">' + esc(e.label) + '</span>' +
        '<ul class="evsub small">' + (e.seen_words ? '<li>' + esc(e.seen_words) + '</li>' : '') + (e.model_words ? '<li>' + esc(e.model_words) + '</li>' : '') +
        '<li>' + esc(e.expects_words) + '</li>' + (e.why_words ? '<li class="why">' + esc(e.why_words) + '</li>' : '') +
        (e.per_roll_words ? '<li class="roll">' + esc(e.per_roll_words) + '</li>' : '') + '</ul></li>';   // SPEC30 package 10
    }
    var rest = items.slice(3);
    return '<ul class="evid">' + items.slice(0, 3).map(li).join('') + '</ul>' +
      (rest.length ? '<details class="more evmore"><summary>' + rest.length + ' more ' + esc(more) + '</summary><ul class="evid">' + rest.map(li).join('') + '</ul></details>' : '');
  }

  function causeDetail(c) {
    var nl = c.not_looked_at.length ? '<ul class="evid">' + c.not_looked_at.map(function (x) {
      var qs = x.questions.filter(function (q) { return Q[q]; });
      return '<li>' + esc(x.label.charAt(0).toUpperCase() + x.label.slice(1)) + (qs.length ? ' <button type="button" class="btn link" data-answer="' + esc(qs.join(',')) + '">Answer this</button>' : '') +
        (S.openChecks['nl-' + c.id + '-' + qs.join(',')] ? inlineQs(qs) : '') + '</li>';
    }).join('') + '</ul>' : '<p class="empty">Everything this cause looks at has an answer.</p>';
    return '<div class="detail" id="detail-' + c.id + '"><div class="top"><div>' + picto(c.pictogram, true) + '</div><div><h3>' + esc(c.name) + '</h3>' +
      '<p>' + esc(c.description) + '</p><p>' + standWords(c) + ' <span class="num small">score ' + c.score + ', place ' + c.rank + ' of 20</span></p></div></div>' +
      '<div class="cols"><div><h4>What fits</h4>' + evidList(c.fits_because, 'Nothing entered speaks for it yet.', c.fits_because.length - 3 === 1 ? 'line that fits' : 'lines that fit') + '</div>' +
      '<div><h4>What speaks against it</h4>' + evidList(c.speaks_against, 'Nothing entered speaks against it.', c.speaks_against.length - 3 === 1 ? 'line that speaks against it' : 'lines that speak against it') + '</div></div>' +
      // SPEC30 package 10: a roll fact the mark rule's evidence line does not carry, one plain line
      (c.roll_lines && c.roll_lines.length ? c.roll_lines.map(function (t) { return '<p class="small rollfact">' + esc(t) + '</p>'; }).join('') : '') +
      '<h4>Not looked at yet</h4>' + nl + '<h4>How to check on the floor</h4><p>' + esc(c.short_check || c.how_to_check) + '</p>' +
      (c.short_check ? checkFold('cc-' + c.id, [c.how_to_check], c.short_check) : '') +
      (c.candidate_pitch ? '<h4>A candidate spacing (not evidence)</h4><p>' + esc(c.candidate_pitch.text) + '</p><ul class="small">' + c.candidate_pitch.rows.map(function (r) { return '<li>' + esc(r.text) + '</li>'; }).join('') + '</ul>' : '') + '</div>';
  }

  // inline answers for the check-and-update loop (edits pending changes of the shown run)
  var PEND = {get: function (id) {
    if (Object.prototype.hasOwnProperty.call(S.pending, id)) { return S.pending[id]; }
    var v = S.runAnswers ? S.runAnswers.values[id] : null; return v === undefined ? null : v;
  }, prefix: 'p', origin: false};
  // interface review package 2 (finding 3): "Update the result" and "Discard" sit directly under
  // the answer they belong to, inside the opened block
  function inlineQs(ids) {
    var drawn = ids.filter(function (id) { return Q[id].kind !== 'positions' && Q[id].kind !== 'nozzles'; });
    return '<div class="inline-q">' + ids.map(function (id) {
      return Q[id].kind === 'positions' || Q[id].kind === 'nozzles' ? '<p class="small">Change this one in the answers (it needs the drawing): <button type="button" class="btn link" data-goto="' + id + '">open the question</button></p>' : renderQ(Q[id], PEND);
    }).join('') + (drawn.length ? pendingBar() : '') + '</div>';
  }
  function pendingBar() {
    var ids = Object.keys(S.pending);
    if (!ids.length) { return '<div class="pending idle noprint" role="status"><span class="small soft">Choose an answer above, then update the result.</span></div>'; }
    return '<div class="pending noprint" role="status"><span>Changed: ' + esc(ids.map(function (i) { return qWord(Q[i]) + ' → ' + fmtVal(Q[i], S.pending[i]); }).join('; ')) +
      '</span><span class="pbtns"><button type="button" class="btn primary" data-update="1">Update the result</button><button type="button" class="btn" data-discard="1">Discard</button></span></div>';
  }

  // the rule of the trust level: a line per sentence that names a level (issue 88, family 10)
  function ruleHtml(rule) {
    var xs = rule.replace(/\. (?=(?:LOW|MODERATE|Never) )/g, '.\n').split('\n');
    return '<p class="small soft">' + esc(xs[0]) + '</p>' + (xs.length > 1 ? '<ul class="small soft">' + xs.slice(1).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '');
  }
  function trustBox(t, where, fixedLow) {
    var words = {LOW: 'Low', MODERATE: 'Moderate', FAIR: 'Fair'};
    return '<div class="trustwrap ' + where + '"><div class="trust" aria-label="Trust level"><strong>Trust level: ' + words[t.level] + '</strong>' +
      '<div class="meter" role="img" aria-label="Trust level ' + words[t.level] + ', step ' + t.step + ' of 3">' +
      t.levels.map(function (l) { return '<span class="' + (l === t.level ? 'on' : '') + '">' + words[l] + '</span>'; }).join('') + '</div>' +
      (fixedLow ? '<p class="small">' + esc(fixedLow) + '</p>' : t.level === 'LOW' ? '<p class="small">Low is the normal level until your own mill values and more observations are entered.</p>' : '') +
      '<details' + (S.trustOpen !== false ? ' open' : '') + ' data-trust="1"><summary>Why not higher?</summary><ul class="small">' +
      (t.reasons.length ? t.reasons.map(function (r) {
        var m = /^(.*?): (.{80,})$/.exec(r.text);
        return m ? '<li>' + esc(m[1]) + '. <details class="inline"><summary>Which ones</summary>' + esc(m[2]) + '</details></li>' : '<li>' + esc(r.text) + '</li>';
      }).join('') : '<li>No cap applies; the level is never higher than fair because nothing has been compared with plant data.</li>') +
      '</ul><details class="noprint"><summary class="small">The rule</summary>' + ruleHtml(t.rule) + '</details></details></div>' +
      '<p class="small soft noprint">The full list of what this tool assumes and cannot decide is in the list of limitations in the tool\'s documentation.</p></div>';
  }

  // issue 88: the first screen. The headline card holds what was screened, the result, one
  // statement of what it is and is not, and the trust level in one line; every other text of the
  // card is in its fold. The first checks stand beside or under it, each with its cause and that
  // cause's standing; the full list is the card "What to check next"
  function moreAbout(html) {
    return '<details class="more hmore noprint" data-more="about"' + (S.openMore && S.openMore.about ? ' open' : '') + '><summary>More about this result</summary>' + html + '</details>';
  }
  function trustLine(t) {
    var w = {LOW: 'Low', MODERATE: 'Moderate', FAIR: 'Fair'}[t.level];
    return '<p class="trustline"><strong>Trust level: ' + w + '.</strong> ' + (t.short ? esc(t.short) + ' ' : '') + '<a class="noprint" href="#trust" data-jump="trust">Why, and the rule</a></p>';
  }
  function shortHead(sum) {
    var hl = sum.headline;
    return (hl.screened ? '<p class="screened">' + esc(hl.screened) + '</p>' : '') + '<p class="text">' + esc(hl.lead || hl.text) + '</p>' +
      (hl.also ? '<p class="also">' + esc(hl.also) + '</p>' : '') + (hl.limits || []).map(function (t) { return '<p class="also hlimit">' + esc(t) + '</p>'; }).join('') +
      '<p class="statusline"><span aria-hidden="true">ⓘ</span><span>' + esc(hl.statement || sum.status_words) + '</span></p>' + trustLine(sum.trust);
  }
  // issue 88, family 6: the one list behind "Check first" (its first five) and "What to check
  // next" (all of it): the open checks by the standing of their cause, the checks of the changes
  // named, then the answered ones. A rule-based summary and one stored before revision 14 have no
  // such list: it is put together from the headline's checks and the full texts
  function checkRows(sum) {
    if (sum.check_rows) { return sum.check_rows; }
    var held = {};
    function row(c) {
      var line = isNum(c.index) ? sum.next_checks[c.index] : null, full = line ? line.text : c.text;
      if (line) { held[c.index] = true; }
      return Object.assign({}, c, {questions: line ? line.questions : [], full: full && full !== c.short ? [full] : []});
    }
    var head = (sum.headline.checks || []).map(row);
    var hist = sum.next_checks.filter(function (c) { return c.first; }).map(function (c) { return Object.assign({}, c.first, {questions: [], full: [c.text]}); });
    var rest = sum.next_checks.filter(function (c, i) { return !c.first && !held[i]; }).map(function (c) { return {short: c.text, cause: '', questions: c.questions, answered: c.answered, full: []}; });
    function which(xs, done) { return xs.filter(function (c) { return !!c.answered === done; }); }
    return which(head, false).concat(hist, which(rest, false), which(head, true), which(rest, true));
  }
  function checkCause(c) {
    return c.cause ? '<span class="fcc">' + esc(c.cause) + (c.standing_words ? ' <b class="fcs s-' + esc(FIRST_CLASS[c.standing] || 'none') + '">' + esc(c.standing_words) + '</b>' : '') +
      (c.answered ? ' ' + DONE_TAG : '') + '</span>' : c.answered ? DONE_TAG : '';
  }
  var DONE_TAG = '<span class="tag done"><span aria-hidden="true">✓</span> answered</span>';
  // the long text a short check stands for: how it is done, what the result means, what else to look at
  function checkFold(key, full, short) {
    return full.length ? '<details class="rowmore notesfold" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>Check in full<span class="sr">: ' + esc(short) + '</span></summary><div class="rowbody">' +
      full.map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</div></details>' : '';
  }
  function firstChecks(sum) {
    var all = checkRows(sum), cs = all.filter(function (c) { return c.cause; }).slice(0, 5);
    if (!cs.length) { return ''; }
    return '<section class="card firstchecks noprint" aria-labelledby="firstchecks-h"><h2 id="firstchecks-h">Check first</h2>' + (sum.headline.checks_note ? '<p class="small fcnote">' + esc(sum.headline.checks_note) + '</p>' : '') + '<ol>' + cs.map(function (c) {
      return '<li><span class="fct">' + esc(c.short) + '</span> ' + checkCause(c) + '</li>';
    }).join('') + '</ol><p class="fcall"><a href="#checknext" data-jump="checknext">All checks (' + all.length + ')</a></p></section>';
  }
  var FIRST_CLASS = {CONSISTENT_LEADING: 'best', CONSISTENT: 'fits', WEAKENED: 'weak', CONTRADICTED: 'no', fits: 'best', open: 'none'};

  function profileLine(sum, run) {
    var p = sum.profile || {id: run.profile, label: run.profile, left_out: []};
    return '<div class="profile"><span><strong>' + esc(p.label) + ' run</strong>' + (isNum(run.elapsed_s) ? ' (' + Math.round(run.elapsed_s) + ' s)' : '') + '.</span>' +
      (p.left_out && p.left_out.length ? '<details><summary>What the quick run left out (' + p.left_out.length + ')</summary><ul class="small">' +
        p.left_out.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>' +
        '<button type="button" class="btn noprint" data-rerun="' + run.id + '" data-profile="detailed">Run in detail</button>' : '<span>The case as entered, nothing left out.</span>') + '</div>';
  }

  function changeBox(sum) {
    var cmp = sum.compared_with_base;
    if (!cmp) { return ''; }
    var main = cmp.changes.filter(function (c) { return c.standing_before !== c.standing_after || c.score_before !== c.score_after; });
    var moved = cmp.changes.length - main.length;
    var line = cmp.line ? '<p class="cline"><strong>' + esc(cmp.line) + '</strong> <span class="small soft">(' + esc((S.run.changes || []).join(', ')) + ')</span></p>' :
      '<strong>What changed since the earlier result</strong> (' + esc((S.run.changes || []).join(', ')) + ')';
    return '<div class="change" role="status" id="changeline">' + line + (cmp.version_note ? '<p class="banner">' + esc(cmp.version_note) + '</p>' : '') + (cmp.line ? '<details class="cmore"><summary>Cause by cause</summary>' : '') +
      (main.length ? '<ul>' + main.map(function (c) {
        return '<li><strong>' + esc(c.name) + '</strong>: ' + (c.standing_before !== c.standing_after ? esc(standingWordsOf(c.standing_before)) + ' → <strong>' + esc(standingWordsOf(c.standing_after)) + '</strong>, ' : esc(standingWordsOf(c.standing_after)) + ', ') +
          'score ' + c.score_before + ' → ' + c.score_after + ', place ' + c.rank_before + ' → ' + c.rank_after + '</li>';
      }).join('') + '</ul>' : '<p>No cause changed its standing or score.</p>') +
      (moved ? '<p class="small">' + moved + ' other cause' + (moved > 1 ? 's' : '') + ' moved place only because of the change above.</p>' : '') +
      (cmp.trust ? '<p>' + esc(cmp.trust.replace(/\bLOW\b/g, 'low').replace(/\bMODERATE\b/g, 'moderate').replace(/\bFAIR\b/g, 'fair')) + '</p>' : '') +
      (cmp.line ? '</details>' : '') + (S.run && S.run.base_deleted ? '<p class="small soft">Made from a run that was deleted since.</p></div>' :   // SPEC28 4.7
      '<button type="button" class="btn noprint" data-open-run="' + cmp.base_run_id + '">Back to the earlier result</button> <span class="small soft">In the bars, the thin grey line is the earlier score.</span></div>');
  }
  function standingWordsOf(s) { return M.standing_words[s] || s; }

  function stripResult(sum, compact) {
    var sv = sum.strip_view;
    if (!sv.available) { return '<p class="empty">No across-the-width picture: this case has no spray header or width model.</p>'; }
    var bw = sv.band_width_m;
    var svg = drawStrip({label: 'Across the width: bands you saw, positions the model predicts, nozzles and the roll growth', barrel: sv.barrel_length_m,
      edge: sv.strip_start_m, width: sv.strip_end_m - sv.strip_start_m,
      nozzles: (sv.nozzles || []).map(function (n) { return {pos: n.position_m, index: n.index, number: n.number, level: n.level}; }),
      bands: sv.observed_positions_m.map(function (x) { return {x: x, w: bw}; }), result: sv, compact: compact, rows: sv.spray_row_count || 1});
    if (compact) { return svg; }
    var items = [LEG_BAND];
    sv.predicted.forEach(function (p) { if (p.positions_m.length) { items.push(legKind(p.kind, p.label)); } });
    if (sv.nozzles) {
      items.push({icon: '<circle cx="15" cy="8" r="6" fill="url(#half)" stroke="var(--ink)"/>', text: 'Weak nozzle (half filled); blocked: filled with a cross'});
    }
    if (sv.thermal_profile) { items.push({icon: '<path d="M2 12q8 0 13-8q5 8 13 8" fill="none" stroke="var(--orange)" stroke-width="2"/>', text: 'Roll growth across the barrel (bumps are hot stripes)'}); }
    if (sv.matches.some(function (m) { return m.links.some(function (l) { return l.matched; }); })) {
      items.push({icon: '<line x1="4" y1="14" x2="26" y2="2" stroke="var(--green)" stroke-width="2" stroke-dasharray="3 2"/>', text: 'Your band matches a predicted position (within ' + mmSmall(sv.tolerance_m) + ')'});
    }
    var listRows = sv.observed_positions_m.map(function (x, i) {
      var hits = [];
      sv.matches.forEach(function (m) { m.links.forEach(function (l) { if (l.matched && Math.abs(l.observed_m - x) < 1e-9) { hits.push(m.label.toLowerCase() + ' at ' + mmInt(l.predicted_m - sv.strip_start_m)); } }); });
      return '<li>Band ' + (i + 1) + ' at ' + mmInt(x - sv.strip_start_m) + ': ' + (hits.length ? 'matches ' + esc(hits.join('; ')) : 'no predicted position within ' + mmSmall(sv.tolerance_m)) + '</li>';
    }).join('');
    return '<div class="fig">' + svg + '</div>' + legend(items) + '<details><summary>The same as a list</summary><ul class="small">' + (listRows || '<li>No band positions entered.</li>') + '</ul></details>';
  }

  // the printed page: the flatness roll chart beside the strip picture (the page has room there)
  function shapemeterPrint(sum) {
    var v = sum.shapemeter_view;
    if (!v || !v.available) { return ''; }
    // SPEC28 package 10: the flatness roll card's chart, drawn by the adapter for the printed page
    var card = (sum.addon_cards || []).filter(function (x) { return x.chart && x.chart.type === 'zones'; })[0];
    if (!card || !card.chart_description) { return ''; }
    return '<div class="printonly smprint"><p class="smprint-h"><strong>What your flatness roll would show</strong> (bars: zone readings; line: modelled flatness; dashed: band level)</p>' +
      ecPrintChart(card) + '<p class="smprint-w">' + esc(v.caveat) + '</p></div>';
  }
  // the printed page: the flatness-control card in a compact form (takeaway, valve map, the
  // fixed sentence); its card on the screen is folded under its heading
  function loopPrint(sum) {
    var c = (sum.addon_cards || []).filter(function (x) { return x.id === 'loop' && x.chart; })[0];
    if (!c) { return ''; }
    return '<div class="printonly lpprint"><p class="smprint-h"><strong>' + esc(c.title) + '</strong>: ' + esc(c.takeaway) + '</p>' +
      ecPrintChart(c) + '<p class="smprint-w">' + esc(c.caveat || '') + '</p></div>';
  }
  // the printed page: the cards of the mill's data sheet, the roll drawings and the product
  // rules (SPEC23 package 11) in a compact form: title and takeaway, the chart, the caveat
  function phase3aPrint(sum) {
    var cs = (sum.addon_cards || []).filter(function (x) { return ['milllimits', 'rollstack', 'recipe'].indexOf(x.id) >= 0; });
    if (!cs.length) { return ''; }
    return '<section class="card printonly p3print">' + cs.map(function (c) {
      return '<div class="lpprint"><p class="smprint-h"><strong>' + esc(c.title) + '</strong>: ' + esc(c.takeaway) + '</p>' +
        (c.chart ? (ecCardMoved(c.chart) ? ecPrintChart(c) : chartSvg(c.chart)) : '') + meaningBlock(c) + '<p class="smprint-w">' + esc(c.caveat || '') + '</p></div>';
    }).join('') + '</section>';
  }
  // interface review package 2 (finding 3, A8) and issue 88: every check in one list, in the order
  // of checkRows; five to read, the rest in a fold
  function nextChecks(sum) {
    var all = checkRows(sum).map(function (c, i) { return {c: c, key: 'nc-' + i, qs: c.questions.filter(function (q) { return Q[q]; })}; });
    if (!all.length) { return '<p class="empty">No further checks listed.</p>'; }
    // SPEC28 package 9 (T11): keep the checks still open, or those answered (06f_tables.js)
    var cs = checksState(sum, all);
    TBL.next_checks = {draw: function () { return '<div class="tblock" data-table="next_checks">' + nextChecks(sum) + '</div>'; },
      act: function (a, v) { if (a !== 'cfilter') { return false; } cs.st.filter = cs.st.filter[v] ? {} : (v === 'open' ? {open: true} : {answered: true}); tableRedraw('next_checks', '[data-tc="next_checks"][data-act="cfilter"][data-v="' + v + '"]'); return true; },
      say: function () { return checksState(sum, all).list.length + ' of ' + all.length + ' checks shown.'; }};
    function li(x, k) {
      var open = S.openChecks[x.key];
      return '<li id="' + x.key + '" class="' + (k >= 3 ? 'pr-hide' : '') + (x.c.answered ? ' answered' : '') + '"><div class="row"><div><span class="fct">' + esc(x.c.short) + '</span> ' + checkCause(x.c) + checkFold(x.key + '-full', x.c.full, x.c.short) + '</div>' +
        (x.qs.length ? '<button type="button" class="btn noprint" data-check="' + x.key + '" data-qs="' + esc(x.qs.join(',')) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' + (open ? 'Close' : x.c.answered ? 'Change the answer' : 'I have checked this') + '</button>' :
          '<span class="small soft noprint">No question in the form: note what you find.</span>') + '</div>' +
        (open ? inlineQs(x.qs) : '') + '</li>';
    }
    var rows = cs.list.map(li), more = rows.length - 5;
    return checksTools(cs) + '<ul class="checklist">' + rows.slice(0, 5).join('') + '</ul>' +
      (more > 0 ? '<details class="more noprint" data-jumpopen="1" data-more="checks"' + (S.openMore && S.openMore.checks ? ' open' : '') + '><summary>' + more + ' more check' + (more > 1 ? 's' : '') + '</summary><ul class="checklist">' + rows.slice(5).join('') + '</ul></details>' : '') +
      (rows.length > 3 ? '<p class="printonly small">… and ' + (rows.length - 3) + ' more (see the app).</p>' : '');
  }

  // issue 95: "What changed before it started": one short row per change ticked or history
  // question answered yes (the published defects, the one check that separates it, how many
  // sources and the row's note; the source ids are in the report); nothing when nothing was named
  function historyCard(v) {
    if (!v || !v.rows || !v.rows.length) { return ''; }
    return '<section class="card" id="history"><h2>' + esc(v.title) + '</h2><p class="howto">' + esc(v.lead) + '</p><ul class="histrows">' +
      v.rows.map(function (r) {
        // no source ids on the page (the report names them): how many sources, and the row's note
        var n = r.sources.length;
        var src = 'From ' + n + ' published source' + (n === 1 ? '' : 's') + ', named in the report';
        return '<li data-hist="' + esc(r.id) + '"><p class="hname"><strong>' + esc(r.label) + '</strong></p>' +
          '<p><span class="hlab">Published:</span> ' + esc(r.defects) + '</p>' +
          '<p><span class="hlab">Check:</span> ' + esc(r.check) + '</p>' +
          '<p class="small soft hsrc">' + esc(src) + (r.note ? ': ' + esc(r.note.charAt(0).toLowerCase() + r.note.slice(1)) : '.') + '</p></li>';
      }).join('') + '</ul></section>';
  }

  function whatIfCard() {
    var a = S.runAnswers ? S.runAnswers.values : {};
    var w = S.whatif || {};
    function stepper(id, label, unit, stepv, v) {
      return '<div><label class="w" for="wi-' + id + '">' + esc(label) + '</label><div class="stepper"><button type="button" data-wstep="' + id + '" data-d="' + (-stepv) + '" aria-label="Less">−</button>' +
        '<input type="number" step="any" id="wi-' + id + '" data-wi="' + id + '" value="' + (isNum(v) ? esc(v) : '') + '"><button type="button" data-wstep="' + id + '" data-d="' + stepv + '" aria-label="More">+</button>' +
        '<span class="unit">' + unit + '</span></div></div>';
    }
    var g = S.resultGeometry;
    var nn = g && g.nozzles ? g.nozzles.length : 0;
    var h = '<p class="howto">Change one or two values of this run. The result is what the model says would change, not what will happen on the mill.</p><div class="whatif">' +
      stepper('exit_gauge', 'Exit gauge (must stay below ' + sig(a.entry_gauge, 4) + ' µm)', 'µm', isNum(a.exit_gauge) ? Math.max(0.5, Math.round(a.exit_gauge * 0.05 * 10) / 10) : 1, 'exit_gauge' in w ? w.exit_gauge : a.exit_gauge) +
      stepper('exit_speed', 'Exit speed', 'm/min', 30, 'exit_speed' in w ? w.exit_speed : a.exit_speed) +
      stepper('exit_tension', 'Exit tension (stress, 0 or more)', 'MPa', 2, 'exit_tension' in w ? w.exit_tension : a.exit_tension);
    if (nn) {
      h += '<div><label class="w" for="wi-noz">One nozzle</label><div class="numrow"><select id="wi-noz" data-wi="noz"><option value="">none</option>' +
        g.nozzles.map(function (n) { return '<option value="' + n.index + '"' + (String(w.noz) === String(n.index) ? ' selected' : '') + '>Nozzle ' + n.number + ' (' + mmInt(n.position_m - g.strip_start_m) + ')</option>'; }).join('') +
        '</select><select id="wi-nozstate" data-wi="nozstate"><option value="weak"' + (w.nozstate === 'weak' ? ' selected' : '') + '>weak</option><option value="blocked"' + (w.nozstate === 'blocked' ? ' selected' : '') + '>blocked</option></select></div></div>';
    }
    h += '</div><p><button type="button" class="btn primary" data-trywhatif="1">Try it</button> <span class="err" role="alert">' + esc(S.whatifError || '') + '</span></p>';
    if (S.compare) { h += compareHtml(S.compare); }
    return h;
  }

  function compareHtml(cmp) {
    function col(title, sum) {
      return '<div><h3>' + esc(title) + '</h3><p class="small">' + esc(sum.headline.text) + '</p>' + barsHtml(sum, sum.shortlist_ids.slice(0, 6), {compact: true}) +
        (sum.strip_view.available && sum.family.observed !== 'transverse' ? '<div class="fig">' + stripResult(sum, true) + '</div>' : '') + gaugeTable(sum) + '</div>';
    }
    return '<div class="change"><strong>What the model says would change</strong> (' + esc(cmp.changes.join(', ')) + '). Not what will happen.' +
      '<p>' + esc(cmp.diff) + '</p><div class="compare">' + col('This run', cmp.before) + col('What-if', cmp.after) + '</div>' +
      '<button type="button" class="btn" data-open-run="' + cmp.afterId + '">Open the what-if result</button></div>';
  }
  function notesHtml(sum) {
    // issue 88, family 10: a note for several reasons lists them
    function li(f) {
      return '<li>' + esc(f.text) + (f.items ? '<ul class="small">' + f.items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : f.what_to_do ? '<br>' : '') +
        (f.what_to_do ? '<span class="small soft">What to do: ' + esc(f.what_to_do) + '</span>' : '') + '</li>';
    }
    // under the heading "No action needed", a bare "No action." is not said again
    function quiet(f) { return li(/^No action( needed)?\.$/.test(f.what_to_do) ? {text: f.text} : f); }
    var ns = sum.notes_screen;
    if (!ns) { return '<ul class="flags">' + sum.flags_plain.map(li).join('') + '</ul>'; }      // a run stored before
    // SPEC28 package 9 (T10): a search over the notes and "asks for something" (06f_tables.js);
    // while one is in force, the notes that match in one list
    var nst = notesState(sum);
    TBL.notes = {draw: function () { return notesHtml(sum); }, body: function () { return notesBody(); },
      say: function () { var n2 = notesState(sum); return n2.on ? n2.hits.length + ' of ' + n2.all.length + ' notes shown.' : 'Every note shown.'; }};
    function notesBody() {
      var n2 = notesState(sum);
      if (!n2.on) { return notesPlain(); }
      return activeLine('notes', [(n2.ask ? 'Notes that ask for something' : 'Notes') + (String(n2.q || '').trim() ? ' with "' + String(n2.q).trim() + '"' : '') + ': ' + n2.hits.length + ' of ' + n2.all.length]) +
        (n2.hits.length ? '<ul class="flags">' + n2.hits.map(li).join('') + '</ul>' : '<p class="small soft">No note matches.</p>');
    }
    return '<div class="tblock" data-table="notes">' + notesTools(sum, nst) + '<div data-tbody="notes">' + notesBody() + '</div></div>';
    function notesPlain() {
    return (ns.shown.length ? '<ul class="flags">' + ns.shown.map(li).join('') + '</ul>' : '') +
      (ns.folded.length ? '<details class="more notesfold" data-notes="1"' + (S.notesOpen ? ' open' : '') + '><summary>' + esc(ns.fold_line) + '</summary>' +
        (ns.folded_action ? [['Ask for something', ns.folded_action], ['No action needed', ns.folded_quiet]].filter(function (g) { return g[1].length; }).map(function (g) {
          return '<h4 class="nfh">' + g[0] + ' (' + g[1].length + ')</h4><ul class="flags">' + g[1].map(g[1] === ns.folded_quiet ? quiet : li).join('') + '</ul>';
        }).join('') : '<ul class="flags">' + ns.folded.map(li).join('') + '</ul>') + '</details>' : '');
    }
  }
  // interface review package 2 (finding 1): the result's own sticky bar: back to the answers, a
  // chip per card that is on this result, the report
  function resultBar(items, run) {
    return '<nav class="resbar noprint" aria-label="This result"><button type="button" class="btn rb-back" data-back-input="1">Change the answers</button>' +
      '<div class="rb-chips">' + items.map(function (it) { return '<a class="rb-chip" href="#' + it[0] + '" data-jump="' + it[0] + '">' + esc(it[1]) + '</a>'; }).join('') + '</div>' +
      (run.report_available !== false ? '<button type="button" class="btn rb-rep" data-report="' + run.id + '">Report</button>' : '') + '</nav>';
  }
  // review round 2: the chip strip fades at its right edge while more chips follow (a phone)
  function barFade() {
    var c = app.querySelector('.rb-chips');
    if (c) { c.classList.toggle('more', c.scrollWidth - c.clientWidth - c.scrollLeft > 2); }
  }
  function gaugeTable(sum) {
    var gv = sum.gauge_view;
    if (!gv.available) { return ''; }
    var p = gv.passes.filter(function (x) { return Math.abs(x.exit_thickness_m - sum.pass.exit_thickness_m) < 1e-12; })[0] || gv.passes[gv.passes.length - 1];
    return '<table class="small"><caption class="soft">Pass ' + esc(p.label) + '</caption>' + gv.quantities.map(function (q) {
      var v = p.values[q.key], f = q.unit === 'um' ? 1e6 : 1e-6;
      return '<tr><td>' + esc(q.label) + '</td><td class="num">' + (isNum(v) ? sig(v * f, 3) + ' ' + esc(q.unit_label) : '–') + '</td></tr>';
    }).join('') + '</table>';
  }

  // issue 95 (rank 2): the result of any other kind than bands: published rules. The same
  // pattern as the band result, kept simple: the headline with the trust level, the shortlist as
  // rows (no score bars), what changed before it started, what to check next, the limitations;
  // no source ids (the report names them)
  var FAULT_STANDING_CLASS = {fits: 'k-within', open: 'k-close', does_not_fit: 'k-outside'};
  // issue 101: the plant's and the catalogues' other names of a cause, so that a search finds it;
  // the words that name the fault itself stand once above the list (also_called_line)
  function alsoCalled(c) { return c.also_called ? '<p class="small soft alsoc">Also called: ' + esc(c.also_called) + '.</p>' : ''; }
  // issue 88: a row shows short lines only (its answers, the short check, the first computed line,
  // and what is our reading and not published); the full texts are in the row's own fold, whose
  // state is kept by its key when the page is drawn again
  function faultFold(r) {
    function line(lab, t) { return t ? '<p><span class="hlab">' + lab + '</span> ' + t + '</p>' : ''; }
    function all(lab, first, xs) { return first.more ? line(lab, esc(xs.join('; ')) + '.') : ''; }
    var key = 'row-' + r.id, n = r.sources_count;
    return '<details class="rowmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>More about this cause<span class="sr">: ' + esc(r.name) + '</span> · ' + n + ' source' + (n === 1 ? '' : 's') + '</summary><div class="rowbody">' +
      all('All that speaks for it:', r.speaks_for_first, r.speaks_for) + all('All that speaks against it:', r.speaks_against_first, r.speaks_against) +
      line('Check in full:', esc(r.check)) +
      line('Computed in full:', r.computed_lines.length ? esc(r.computed_lines.join(' ')) + (r.computed_note ? ' <span class="small soft">' + esc(r.computed_note) + '</span>' : '') : '') +
      line('How it happens:', esc(r.mechanism)) +
      line('Sources (' + n + ') and how sure this is:', esc(r.sources_line) + (r.note ? ': ' + esc(r.note.charAt(0).toLowerCase() + r.note.slice(1)) : '.') + ' ' + esc(r.read_line) + '.') + '</div></details>';
  }
  function faultRow(r) {
    function line(lab, f) { return f.items.length ? '<p><span class="hlab">' + lab + '</span> ' + esc(f.items.join('; ')) + (f.more ? '; + ' + f.more + ' more' : '') + '.</p>' : ''; }
    return '<li data-fault="' + esc(r.id) + '" data-standing="' + esc(r.standing) + '"><p class="hname">' + m3dfName(r) + ' <span class="tag fstand ' + (FAULT_STANDING_CLASS[r.standing] || '') + '">' + esc(r.standing_words) + '</span>' + (r.basis_words ? ' <span class="basis" data-basis="' + esc(r.basis) + '">' + esc(r.basis_words) + '</span>' : '') + '</p><div class="fwhy">' + line('Speaks for it:', r.speaks_for_first) + line('Speaks against it:', r.speaks_against_first) +
      alsoCalled(r) + '</div><div class="fdo"><p><span class="hlab">Check:</span> ' + esc(r.short_check) + '</p>' +
      (r.computed_short ? '<p class="fcomp"><span class="hlab">Computed:</span> ' + esc(r.computed_short).replace(/ %/g, '\u00a0%') + '</p>' : '') + '</div>' + faultFold(r) + '</li>';
  }
  // the general lines of the kind: three to read, the rest in a fold
  function alwaysTrue(xs) {
    function ul(a) { return '<ul class="small">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
    var rest = xs.slice(3);
    return ul(xs.slice(0, 3)) + (rest.length ? '<details class="rowmore" data-more="always"' + (S.openMore && S.openMore.always ? ' open' : '') + '><summary>' + rest.length + ' more, always true</summary>' + ul(rest) + '</details>' : '');
  }
  // the marks of the picture "Where across the width", one per line (the fold of its "how to read")
  var WHERE_POINTS = ['The strip is seen from above, with the spray header over it.', 'Solid bars are the bands you saw.', 'Outlined boxes with a letter are where the model puts a candidate.',
    'The line above shows where the roll grows.', 'Hover, tap or tab to a mark for its position.'];
  // issue 88, family 5: where the numbers of a computed block come from, one line
  function basisLine(v) { return v && v.basis ? '<p class="small soft cbasis">' + esc(v.basis) + '</p>' : ''; }
  function directionHtml(gv) {
    if (!gv.direction_short) { return gv.direction_text ? '<p>' + esc(gv.direction_text) + '</p>' : ''; }
    return '<details class="more"><summary>The direction in numbers</summary><ul class="small">' + gv.direction_more.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  function renderFaultResult(st) {
    var sum = st.summary, run = st.run, fv = sum.fault_view;
    var low = 'For this kind of fault the level stays Low: the causes come from published rules.';
    setTopbar('faults');
    S.summary = sum; S.resultGeometry = null;
    var bar = [['shortlist', 'Shortlist']];
    if (sum.history_view) { bar.push(['history', 'Before it started']); }
    bar.push(['checknext', 'Check next'], ['trust', 'Trust']);
    var h = '<div class="wrap result faultres">' + resultBar(bar, run) + '<p class="printonly"><strong>' + esc(M.engine.app.name) + ', ' + esc(sum.fault_kind_words) + ': causes from published rules</strong> — ' + esc(sum.case_name) + '</p>';
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum) + m3dPairOpen(sum) + '<div class="firstscreen">';      // issue 97: the frame and the card only with the 3D view on
    part('The headline', function () {
      h += '<section class="card headcard"><div class="headline"><div>' + shortHead(sum) +
        moreAbout('<p>You described: ' + esc(sum.fault_kind_words) + '.</p><p>' + esc(fv.statement) + '</p>') + '</div></div></section>';
    });
    part('Check first', function () { h += firstChecks(sum); });
    h += '</div>';
    part('On the mill', function () { h += m3dCard(sum); });
    part('The shortlist', function () {
      h += '<section class="card" id="shortlist"><h2>The shortlist</h2>' + (fv.also_called_line ? '<p class="small soft alsoc">' + esc(fv.also_called_line) + '</p>' : '') +
        '<p class="howto">Causes published for ' + esc(FAULT_SHORT[sum.fault_kind] || sum.fault_kind_words) + '. Fits: an answer for it, none against. Open: no answer yet. Does not fit: one against.</p>' +
        (fv.computed_line ? '<p class="small soft cbasis">' + esc(fv.computed_line) + '</p>' : '') + (fv.route ? '<p class="small">' + esc(fv.route.text) + '</p>' : '') + '<ul class="histrows faultrows">' + fv.rows.map(faultRow).join('') + '</ul></section>';
    });
    h += m3dPairClose(sum);
    part('The trust level', function () { h += '<section class="card trust-phone noprint" aria-label="Trust level">' + trustBox(sum.trust, '', low) + '</section>'; });
    part('What changed before it started', function () { h += historyCard(sum.history_view); });
    part('What to check next', function () {
      h += '<section class="card" id="checknext"><h2>What to check next</h2><p class="howto">How to read this: the check that separates each cause that fits or is still open.</p><p class="small soft standstill">Check a roll, nozzle, wiper or coil by hand only with the mill stopped, locked out and secured.</p>' +
        (sum.next_checks.length ? '<details class="more notesfold" data-jumpopen="1" data-more="checks"' + (S.openMore && S.openMore.checks ? ' open' : '') + '><summary>All checks (' + sum.next_checks.length + '), in full</summary><ol class="fchecks">' + sum.next_checks.map(function (c) { return '<li>' + esc(c.text) + '</li>'; }).join('') + '</ol></details>' : '<p class="empty">No further checks listed.</p>') + '</section>';
    });
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool did here and what it never does.</p>' +
        '<div class="trustcols"><div>' + trustBox(sum.trust, 'trust-top', low) + '</div><div><h3>Always true</h3>' + alwaysTrue(sum.limitations) + '</div></div></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway"><button type="button" class="btn" data-report="' + run.id + '">Open the full report</button>' +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button><button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div><div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
  }

  function renderResult(st) {
    var sum = st.summary, run = st.run;
    ecDisposeAll();                       // SPEC28 package 10: no instance outlives its drawing
    if (sum.way_in === 'setup') { renderSetupResult(st); return; }
    if (sum.fault_kind) { renderFaultResult(st); return; }      // issue 95 (rank 2)
    setTopbar('causes');
    S.summary = sum;
    S.resultGeometry = sum.strip_view.available ? {nozzles: sum.strip_view.nozzles, strip_start_m: sum.strip_view.strip_start_m} : null;
    var fam = sum.family.observed;
    var shortIds = sum.shortlist_ids, otherIds = sum.other_family_ids;
    var note = '<p class="screening-note">A shortlist from a screening model that has not been compared with plant data, not a finding.</p>';
    var transverse = fam === 'transverse' || (!sum.strip_view.available && sum.along_view.available);
    var bar = [['shortlist', 'Shortlist'], ['where', transverse ? 'Along the strip' : 'Where'], ['checknext', 'Check next']];
    var asp = addonSplit(sum);
    if (asp.added.length) { bar.push(['sec-' + asp.added[0].group, 'What you added']); }
    else if (asp.start.length) { bar.push(['sec-' + asp.start[0].group, 'From the starting point']); }
    bar.push(['trust', 'Trust']);
    var hl = sum.headline.rest ? '<p class="hrest">' + esc(sum.headline.rest) + '</p>' : '';
    var h = '<div class="wrap result">' + resultBar(bar, run) + '<p class="printonly"><strong>' + esc(M.engine.app.name) + ' summary</strong> — ' + esc(sum.case_name) + '</p>';
    // SPEC28 5.2: the result is drawn part by part; a part that fails is a small card in its
    // place ("This part could not be drawn: …") and the rest is drawn as it is
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum) + m3dPairOpen(sum) + '<div class="firstscreen">';      // issue 97: a frame only with the 3D view on
    part('The headline', function () {
      h += '<section class="card headcard"><div class="headline"><div>' + shortHead(sum) + '<p class="printonly small">' + esc((sum.profile || {}).label || run.profile || '') + ' run.</p>' +
        moreAbout(hl + '<p>' + esc(sum.family.text) + '</p><p>' + esc(sum.status_words) + '</p>' + note + profileLine(sum, run) + addonIndex(sum)) + '</div></div></section>';
    });
    part('Check first', function () { h += firstChecks(sum); });
    h += '</div>';
    part('On the mill', function () { h += m3dCard(sum); });     // issue 97: only with the 3D view on
    part('What could not be assessed', function () {
      var missing = sum.not_assessable.filter(function (x) { return x.kind === 'not_assessable' || x.kind === 'failed'; });
      if (sum.roll_gap_failed && missing.length) {
        h += '<section class="card" id="not-assessed-top"><h2>What could not be assessed</h2><p class="howto">The roll-gap model could not compute the pass where the bands show. These parts are missing; the shortlist below rests on the rest.</p>' +
          '<ul>' + missing.map(function (x) { return '<li><strong>' + esc(x.what) + '</strong>: ' + esc(x.why) + '</li>'; }).join('') + '</ul></section>';
      }
    });
    part('The shortlist', function () {
      h += '<section class="card" id="shortlist"><h2>The shortlist</h2>' + changeBox(sum) + '<p class="howto">Each bar is one possible cause. Bars to the right fit what you entered; bars left of zero do not. Select one for the details.</p>' +
        shortlistBlock(sum, shortIds) +
        (otherIds.length ? '<details class="more"' + (S.otherOpen ? ' open' : '') + ' data-other="1"><summary>Causes of the other kind, and why they do not fit</summary>' + barsHtml(sum, otherIds, {old: S.baseSummary}) + '</details>' : '') +
        '</section>';
    });
    h += m3dPairClose(sum);
    // on a phone the trust panel follows the shortlist (it sits beside the headline on a wide screen)
    part('The trust level', function () { h += '<section class="card trust-phone noprint" aria-label="Trust level">' + trustBox(sum.trust, '') + '</section>'; });
    if (transverse) {
      part('Along the strip', function () {
        h += '<section class="card" id="where"><h2>Along the strip</h2><p class="howto">' + (sum.along_view.predicted_range ? 'Top: the mark spacing you measured. Bottom: where the best-fitting candidate puts its marks. It fits where yours fall in or near the shaded bands.' : 'How to read this: the top strip shows the mark spacing you measured, the bottom one the spacing of the best-fitting candidate with a spacing.') + '</p>' +
          (sum.along_view.available ? '<div class="fig">' + alongSvg(sum.along_view) + '</div>' + (sum.along_view.predicted_range ? '<p class="small slipcap">' + esc(sum.along_view.predicted_range.caption) + '</p>' : '') : '<p class="empty">No spacing measured yet: measure the mark spacing at two speeds to see this picture.</p>') + '</section>';
      });
    } else {
      part('Where across the width', function () {
        h += '<section class="card stripcard" id="where"><h2>Where across the width</h2>' + howTo('The strip seen from above. Solid bars: the bands you saw. Outlined boxes with a letter: where the model puts a candidate.', WHERE_POINTS, 'where', 'Where across the width') +
          shapemeterPrint(sum) + stripResult(sum) + loopPrint(sum) + '</section>';
      });
    }
    part('What changed before it started', function () { h += historyCard(sum.history_view); });
    part('What to check next', function () { h += '<section class="card" id="checknext"><h2>What to check next</h2><p class="howto">How to read this: measurements that would narrow the shortlist. Open one you have done, answer it, and update the result.</p><p class="small soft standstill">Check a roll, nozzle, wiper or coil by hand only with the mill stopped, locked out and secured.</p><div class="tblock" data-table="next_checks">' + nextChecks(sum) + '</div></section>'; });
    resetGloss();
    part('The add-on cards', function () { h += addonCards(sum); });
    part('The printed cards', function () { h += phase3aPrint(sum); });
    part('What if', function () { h += '<section class="card noprint"><h2>What if</h2>' + whatIfCard() + '</section>'; });
    part('Thinner or thicker', function () {
      if (sum.gauge_view.available && sum.gauge_view.passes.length < 2) {
        h += '<section class="card noprint"><h2>Thinner or thicker</h2><p class="empty">Only one pass is known. Add the other passes of the route in step 2 ("The route") to see how the result changes from thick to thin.</p></section>';
      } else if (sum.gauge_view.available) {
        // issue 88, family 5: the conclusion and where it comes from, then the chart; the
        // sentence with its numbers folded under it
        h += '<section class="card noprint" id="gauge-direction"><h2>Thinner or thicker</h2>' + (sum.gauge_view.direction_short ? '<p class="takeaway-line">' + esc(sum.gauge_view.direction_short) + '</p>' : '') + basisLine(sum.gauge_view) + '<p class="howto">One small chart per quantity, passes from thickest (left) to thinnest (right). Hatched passes are left out: not credible, or no roll-gap result.</p>' +
          ecGauge((sum.pass_view_charts || {}).gauge) + directionHtml(sum.gauge_view) + '</section>';
      }
    });
    part('Temperature', function () {
      if (sum.temperature_view.available) {
        h += '<section class="card noprint"><h2>Temperature</h2><p class="howto">How to read this: modelled strip temperature leaving each pass' + ((sum.temperature_view.limit_lines || []).length ? ', against its exit temperature limit' : '') + '.</p>' +
          basisLine(sum.temperature_view) + '<div class="fig" style="max-width:760px">' + ecTemperature((sum.pass_view_charts || {}).temperature) + '</div><p class="small">' + esc(sum.temperature_view.caveat) + '</p></section>';
      }
    });
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool noticed about this case, what it could not assess, and what it never does.</p>' +
        trustBox(sum.trust, 'trust-top') + '<div class="noprint"><h3>Notes on this case</h3>' + notesHtml(sum) + sprayBandsHtml(sum.spray_bands) +
        '<h3 class="noprint">Could not be assessed</h3><ul class="small noprint">' + (sum.not_assessable.length ? sum.not_assessable.map(function (x) { return '<li>' + esc(x.what) + ': ' + esc(x.why) + '</li>'; }).join('') : '<li>Everything was assessed.</li>') + '</ul>' +
        '</div><h3>Always true</h3><ul class="small">' + sum.limitations.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway"><button type="button" class="btn" data-report="' + run.id + '">Open the full engineering report</button>' +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button><button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div><div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
    animateBars();
    chartStops();
    if (fitDrawings()) { renderResult(st); return; }
    ecMount(app);
  }

  // SPEC28 package 9 (T9): the shortlist sorted by score, standing or open questions, kept to
  // one standing, copied as text (06f_tables.js); the bars, their animation and the details stay
  function shortlistBlock(sum, shortIds) {
    var sl = shortlistState(sum, shortIds);
    TBL.shortlist = {draw: function () { var x = shortlistBlock(sum, shortIds); return x; }, after: function () { animateBars(); },
      copy: function (el) { shortlistCopy(sum, shortlistState(sum, shortIds), el); },
      say: function () { var s2 = shortlistState(sum, shortIds); return s2.ids.length + ' causes shown' + (s2.srt ? ', ' + SORT_WORDS[s2.srt] : '') + '.'; }};
    return '<div class="tblock" data-table="shortlist">' + shortlistTools(sum, sl) + (sl.ids.length ? barsHtml(sum, sl.ids, {old: S.baseSummary, reordered: sl.srt === 'open'}) : '<p class="small soft">No cause of the standing chosen.</p>') + '</div>';
  }

  function animateBars() {
    var fills = app.querySelectorAll('.fill[data-left]');
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function go() { for (var i = 0; i < fills.length; i++) { fills[i].style.left = fills[i].getAttribute('data-left') + '%'; fills[i].style.width = fills[i].getAttribute('data-width') + '%'; } }
    if (reduce) { go(); } else { requestAnimationFrame(function () { requestAnimationFrame(go); }); }
  }

  // SPEC28 4.7: "Delete this run" under "Take it with you" (asked first, in the slot below it)
  function deleteButton(run) {
    return '<button type="button" class="btn" data-del-ask="' + run.id + '">Delete this run</button>';
  }
  // ------------------------------------------------------------------ previous runs drawer
  // SPEC28 5.3: a modal dialog (showModal) named by its heading: the page behind it cannot be
  // reached; Tab and Shift-Tab stay inside it; Escape and "Close" give the focus back to the
  // "Previous runs" button (closeDrawer, in 07_events.js). On a phone it fills the screen.
  // issue 88 (family 11): a run in one line of at most 18 words: which way in, when, and its result
  // in a few words (the cause that fits best, or the closest limit), or its state while it has none
  function runLine(r, when, words) {
    var lead = (r.leaders || []).map(function (x) { return x.name; });
    var way = r.way_in === 'setup' ? (r.kind === 'sensitivity' ? 'Set-up check, what moves it' : 'Set-up check') :
      r.fault_kind ? 'Cause of ' + (FAULT_SHORT[r.fault_kind] || 'a fault') : 'Cause of bands';     // issue 95 (rank 2)
    // a set-up run of an earlier version keeps its long sentence for the result page
    var said = r.way_in === 'setup' && r.headline && r.headline.split(' ').length <= 12 ? r.headline : '';
    var got = r.status !== 'done' ? words[r.status] || 'not known' :
      lead.length ? 'fits best: ' + lead[0].replace(/ \(.*\)$/, '') + (lead.length > 1 ? ' and ' + (lead.length - 1) + ' more' : '') :
      said ? said.charAt(0).toLowerCase() + said.slice(1) : r.way_in === 'setup' ? 'done' : 'no single best fit';
    return way + ' · ' + when + ' · ' + got;
  }
  // what the line has no room for, under the pointer (the result page says all of it)
  function runMore(r) {
    var p = (M.profiles[r.profile] || {}).label;
    return [p ? p + ' run' : '', isNum(r.exit_thickness_m) ? gauge(r.exit_thickness_m) : '', r.product ? productName(r.product) : '',
      r.trust ? 'trust ' + r.trust.toLowerCase() : ''].filter(function (x) { return x; }).join(' · ');
  }
  function renderDrawer() {
    var d = document.getElementById('drawer');
    if (!S.drawer) {
      if (d) { if (d.open && d.close) { d.close(); } d.remove(); }
      S.delAsk = null; S.delDone = null; return;
    }
    var opening = !d;
    if (!d) {
      d = document.createElement('dialog'); d.id = 'drawer'; d.className = 'drawer'; d.setAttribute('aria-labelledby', 'drawer-h');
      d.addEventListener('cancel', function (e) { e.preventDefault(); closeDrawer(); });     // Escape
      d.addEventListener('close', function () { if (S.drawer && this.isConnected) { closeDrawer(); } });   // closed by the browser itself
      d.addEventListener('keydown', drawerTab);
      document.body.appendChild(d);
    }
    // SPEC28 4.7: a redraw keeps the focus on the same control (or on the line after a delete)
    var act = document.activeElement, keep = null;
    if (act && d.contains(act)) {
      keep = act.id ? '#' + act.id : act.dataset.delAsk ? '[data-del-ask="' + act.dataset.delAsk + '"]' : act.dataset.openRun ? '[data-open-run="' + act.dataset.openRun + '"]' :
        act.dataset.delKeep ? '[data-del-keep]' : act.dataset.delYes ? '[data-del-yes]' : act.dataset.tc ? backSel(act) : act.dataset.tpick ? '[data-tpick="runs"][value="' + act.value + '"]' : null;
    }
    // SPEC28 package 9 (T8): search, filters by way in and status, two runs compared; the tree
    // of runs made from runs is kept among the runs shown (a run whose parent is not shown
    // stands at the top)
    var rs, kids, roots;
    function prep() {
      rs = runsState(); kids = {}; roots = [];
      var ids = {}; rs.list.forEach(function (r) { ids[r.id] = 1; });
      rs.list.forEach(function (r) { if (r.base_run_id && ids[r.base_run_id]) { (kids[r.base_run_id] = kids[r.base_run_id] || []).push(r); } else { roots.push(r); } });
    }
    prep();
    var stW = {queued: 'waiting', running: 'running', done: 'done', failed: 'failed', cancelled: 'cancelled', interrupted: 'interrupted'};
    function item(r) {
      var when = whenWords(r.created);
      // SPEC28 4.7: a run that has finished (done, failed, cancelled, interrupted) has a delete
      // button beside it; a run that waits or runs has none
      var going = r.status === 'queued' || r.status === 'running';
      var pick = rs.cmp && rs.st.comparing && rs.pickable(r), on = rs.st.picked.indexOf(r.id) >= 0;
      return '<div class="runrow' + (pick ? ' picking' : '') + '">' + (pick ? '<label class="rpick"><input type="checkbox" data-tpick="runs" value="' + r.id + '"' + (on ? ' checked' : '') + (!on && rs.st.picked.length >= 2 ? ' disabled' : '') + '><span class="sr">Compare the run ' + esc(r.name) + '</span></label>' : '') + '<button type="button" class="runitem" data-open-run="' + r.id + '" title="' + esc(runMore(r)) + '"><strong>' + esc(r.name) + (r.name_change ? ' (' + esc(r.name_change) + ')' : '') + '</strong><br><span class="small">' + esc(runLine(r, when, stW)) +
        drawerChange(r) + (r.base_deleted ? '<br>Made from a deleted run' : '') + '</span></button>' +
        (going ? '' : '<button type="button" class="btn rundel" data-del-ask="' + r.id + '" aria-label="Delete the run ' + esc(r.name) + '">Delete</button>') + '</div>' + delAskHtml(r.id);
    }
    // what the run is beside the one it comes from, in its own words (the second step of a
    // set-up check is named by kindW above)
    function drawerChange(r) {
      var k = changeKind(r), ch = esc((r.changes || []).join(', '));
      return k === 'rerun' ? '<br>The same inputs, run again' : k === 'update' ? '<br>Updated: ' + ch : k === 'what_if' ? '<br>What-if: ' + ch : '';
    }
    function tree(list) {
      return '<ul class="runs">' + list.map(function (r) { return '<li>' + item(r) + (kids[r.id] ? tree(kids[r.id]) : '') + '</li>'; }).join('') + '</ul>';
    }
    // SPEC28 4.2: a list that could not be read is never shown as "No runs yet"; 4.7 (O10): the
    // newest 100 runs, with the total
    var more = isNum(S.runsTotal) && S.runsTotal > S.runs.length;
    // SPEC28 7.8: in the installed program, two small buttons open its runs and log folders
    var folders = M.desktop ? '<p class="folders"><button type="button" class="btn small" data-open-folder="runs">Open the runs folder</button><button type="button" class="btn small" data-open-folder="logs">Open the log folder</button></p>' : '';
    d.innerHTML = '<div class="numrow" style="justify-content:space-between"><h2 id="drawer-h">Previous runs</h2><button type="button" class="btn" data-drawer="0">Close</button></div>' + folders +
      (S.delDone ? '<p class="deldone" id="deldone" role="status" tabindex="-1">' + esc(S.delDone) + '</p>' : '') +
      (S.runsBad ? '<div class="runsbad" role="alert"><p>The run list could not be read.</p><button type="button" class="btn" data-runs-retry="1">Try again</button></div>' :
        (more ? '<p class="small soft runcount">' + S.runs.length + ' of ' + S.runsTotal + ' runs shown; the others are in the runs folder.</p>' : '') +
        (S.runs.length ? runsBlock() : '<p class="empty">No runs yet. Answer the three steps and press "Run the screening".</p>'));
    function runsBody() {
      return runsBodyTop(rs) + (rs.list.length ? tree(roots) : '<p class="empty">No run matches.</p>');
    }
    function runsBlock() { return '<div class="tblock" data-table="runs">' + runsTools(rs) + '<div data-tbody="runs">' + runsBody() + '</div></div>'; }
    TBL.runs = {draw: function () { prep(); return runsBlock(); }, body: function () { prep(); return runsBody(); },
      act: function (a, v, el) {
        var st = rs.st;
        if (a === 'way') { st.filter.way = v || null; } else if (a === 'rstatus') { st.filter.status = v || null; }
        else if (a === 'comparing') { st.comparing = !st.comparing; st.picked = []; announce(st.comparing ? 'Select two runs that look for a cause.' : 'Comparing closed.'); }
        else if (a === 'compare') { runsCompare(runsState(), el); return true; }
        else if (a === 'clear') { st.filter = {}; st.q = ''; }
        else { return false; }
        var sel = a === 'clear' ? '#ts-runs, .ttools > summary' : backSel(el);
        renderDrawer();
        var f = document.querySelector('#drawer ' + sel.split(', ').join(', #drawer ')); if (f) { f.focus({preventScroll: true}); }
        return true;
      },
      say: function () { var r2 = runsState(); return r2.list.length + ' of ' + S.runs.length + ' runs shown.'; }};
    if (opening) {
      if (d.showModal) { d.showModal(); } else { d.setAttribute('open', ''); d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); }
      // the first run (or, with none, the first button) takes the focus
      var first = d.querySelector('[data-open-run]') || d.querySelector('button');
      if (first) { first.focus({preventScroll: true}); }
      return;
    }
    var back = keep && d.querySelector(keep); if (back) { back.focus({preventScroll: true}); }
    // the focus never falls out of the dialog when a redraw removed the control it was on
    else if (keep && !d.contains(document.activeElement)) { var c0 = d.querySelector('[data-open-run]') || d.querySelector('button'); if (c0) { c0.focus({preventScroll: true}); } }
  }
  // Tab and Shift-Tab go round inside the dialog (the browser would leave it after the last)
  function drawerTab(e) {
    if (e.key !== 'Tab') { return; }
    var d = document.getElementById('drawer');
    // SPEC28 package 9: the search box, the run checkboxes and the tools fold are stops too
    var all = Array.prototype.slice.call(d.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),summary,[tabindex="0"]')).filter(function (x) { return x.getClientRects().length; });
    if (!all.length) { return; }
    var a = document.activeElement, i = all.indexOf(a);
    if (e.shiftKey && (i <= 0)) { all[all.length - 1].focus(); e.preventDefault(); }
    else if (!e.shiftKey && (i < 0 || i === all.length - 1)) { all[0].focus(); e.preventDefault(); }
  }
  // interface review A10: the time a run was started in local time ("today 08:05")
  function whenWords(iso) {
    var d = iso ? new Date(iso) : null;
    if (!d || isNaN(d.getTime())) { return ''; }
    function two(n) { return (n < 10 ? '0' : '') + n; }
    var hm = two(d.getHours()) + ':' + two(d.getMinutes()), now = new Date();
    var day = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var diff = Math.round((day(now) - day(d)) / 86400000);
    if (diff === 0) { return 'today ' + hm; }
    if (diff === 1) { return 'yesterday ' + hm; }
    var mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()];
    return d.getDate() + ' ' + mon + (d.getFullYear() !== now.getFullYear() ? ' ' + d.getFullYear() : '') + ' ' + hm;
  }
  function productName(id) {
    var n = id; M.products.forEach(function (g) { g.products.forEach(function (p) { if (p.id === id) { n = p.name; } }); }); return n;
  }
  // ------------------------------------------------------------------ glossary: first use per screen
  // Technical terms carry a plain-word tooltip the first time they appear on a screen; the
  // terms and meanings are band_plain.GLOSSARY (one source), sent with /api/meta.
  var glossUsed = {};
  function resetGloss() { glossUsed = {}; }
  function gloss(text) {
    var out = esc(text);
    if (!M || !M.glossary) { return out; }
    Object.keys(M.glossary).sort(function (a, b) { return b.length - a.length; }).forEach(function (term) {
      if (glossUsed[term]) { return; }
      var re = new RegExp('(^|[^\\w-])(' + term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + 's?)(?![\\w-])', 'i');
      var m = re.exec(out);
      if (!m || /<[^>]*$/.test(out.slice(0, m.index + m[1].length))) { return; }
      glossUsed[term] = true;
      var at = m.index + m[1].length, word = m[2];
      var tip = esc(term + ': ' + M.glossary[term]);
      out = out.slice(0, at) + '<span class="term mark" tabindex="0" data-tip="' + tip + '" aria-label="' + esc(word) + ' (' + esc(M.glossary[term]) + ')">' + word + '</span>' + out.slice(at + word.length);
    });
    return out;
  }

  // ------------------------------------------------------------------ chart helpers
  // Every chart is drawn from its spec (band_plain): each series ("mark") has one shape, fill,
  // colour and line style, used for the chart AND its legend by the same function; reference
  // lines and ranges are neutral; the axes carry their titles with units; the legend lists only
  // the marks that are not labelled on the chart. Focusable marks give the exact value (hover,
  // keyboard focus, tap); "The same as a list" is the text alternative.
  var COL = {blue: 'var(--blue)', orange: 'var(--orange)', purple: 'var(--purple)', neutral: 'var(--soft)'};
  var DASH = {solid: '', dashed: '7 4', dotted: '2 3'};
  // the flatness roll chart of the printed page has no card spec: the same marks as the card
  var ZONE_MARKS = {zone_shows: {id: 'zone_shows', label: 'zone that would show', shape: 'bar', fill: 'solid', colour: 'blue', line: 'solid'},
    zone_not: {id: 'zone_not', label: 'zone that would probably not show', shape: 'bar', fill: 'open', colour: 'blue', line: 'solid'},
    profile: {id: 'profile', label: 'modelled flatness', shape: 'line', fill: 'solid', colour: 'orange', line: 'solid'}};
  function markG(inner, tip) {
    return '<g class="mark" tabindex="0" aria-label="' + esc(tip) + '" data-tip="' + esc(tip) + '">' + inner + '</g>';
  }
  function markOf(c, id) {
    var m = ((c && c.marks) || []).filter(function (x) { return x.id === id; })[0];
    return m || ZONE_MARKS[id] || {id: id, label: id, shape: 'circle', fill: 'solid', colour: 'blue', line: 'solid'};
  }
  function paint(m) {
    var col = COL[m.colour] || COL.blue;
    if (m.shape === 'line') { return ' fill="none" stroke="' + col + '" stroke-width="2.4"' + (DASH[m.line] ? ' stroke-dasharray="' + DASH[m.line] + '"' : ''); }
    if (m.fill === 'open') { return ' fill="var(--card)" stroke="' + col + '" stroke-width="2"'; }
    return ' fill="' + col + '"' + (m.shape === 'bar' ? '' : ' stroke="var(--card)" stroke-width="1.5"');
  }
  // one mark at (x, y): the chart and the legend both draw it with this
  function glyph(m, x, y) {
    var tag = ' class="glyph" data-mark="' + esc(m.id) + '"' + paint(m), r = 5;
    if (m.shape === 'diamond') { r = 6; return '<path' + tag + ' d="M' + x + ' ' + (y - r) + 'L' + (x + r) + ' ' + y + 'L' + x + ' ' + (y + r) + 'L' + (x - r) + ' ' + y + 'Z"/>'; }
    if (m.shape === 'square') { return '<rect' + tag + ' x="' + (x - r) + '" y="' + (y - r) + '" width="' + 2 * r + '" height="' + 2 * r + '"/>'; }
    if (m.shape === 'line') { return '<line' + tag + ' x1="' + (x - 11) + '" x2="' + (x + 11) + '" y1="' + y + '" y2="' + y + '"/>'; }
    if (m.shape === 'bar') { return '<rect' + tag + ' x="' + (x - 8) + '" y="' + (y - 5) + '" width="16" height="10"/>'; }
    return '<circle' + tag + ' cx="' + x + '" cy="' + y + '" r="' + r + '"/>';
  }
  function barRect(m, x, y, w, h) { return '<rect class="glyph" data-mark="' + esc(m.id) + '"' + paint(m) + ' x="' + x + '" y="' + y + '" width="' + Math.max(1, w) + '" height="' + Math.max(1, h) + '"/>'; }
  // the legend: the marks the spec lists, each drawn by glyph(), wrapped to the width
  function chartLegend(c, w, y0) {
    var ids = (c && c.legend) || [];
    if (!ids.length) { return {s: '', h: 0}; }
    var x = 4, y = y0 + 9, s = '<g class="legend" role="list" aria-label="Legend">';
    ids.forEach(function (id) {
      var m = markOf(c, id), tw = 30 + String(m.label).length * 6.5;
      if (x > 4 && x + tw > w) { x = 4; y += 20; }
      s += '<g class="legend-item" role="listitem" data-mark="' + esc(id) + '">' + glyph(m, x + 11, y) + '<text x="' + (x + 27) + '" y="' + (y + 4) + '" font-size="12">' + esc(m.label) + '</text></g>';
      x += tw + 14;
    });
    return {s: s + '</g>', h: y - y0 + 18};
  }
  function axisWords(a) { return a ? a.title + (a.unit ? ', ' + a.unit : a.dimensionless ? ' (no unit)' : '') : ''; }
  // the x title under the ticks, wrapped; returns {s, h}
  function xTitle(c, y, w) {
    var t = axisWords(c && c.x_axis);
    if (!t) { return {s: '', h: 0}; }
    return {s: wrapText(4, y, t, w - 8, 'class="axis-title" data-axis="x"'), h: wrapLines(t, w - 8).length * 14.4};
  }
  function refLine(x1, y1, x2, y2, id) { return '<line class="ref" data-ref="' + esc(id) + '" x1="' + x1 + '" x2="' + x2 + '" y1="' + y1 + '" y2="' + y2 + '"/>'; }
  function svgOpen(w, h, label) { return '<svg viewBox="0 0 ' + w + ' ' + Math.ceil(h) + '"' + dwAttr(CUR_KEY, w) + ' role="group" aria-label="' + esc(label) + '">'; }
  function ticks(lo, hi, n) {
    var step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n)));
    [1, 2, 2.5, 5, 10].some(function (k) { if ((hi - lo) / (step * k) <= n) { step *= k; return true; } return false; });
    var out = []; for (var t = Math.ceil(lo / step) * step; t <= hi + 1e-12; t += step) { out.push(Number(t.toFixed(10))); }
    return out;
  }
  var CUR_KEY = null;                          // the card a chart is drawn for (its width key)
  function chartWidth() { return drawW(CUR_KEY); }
  // words in a chart, broken into lines that fit maxW (about 6.4 px a character at 12 px)
  function wrapLines(text, maxW, px) {
    var n = Math.max(8, Math.floor(maxW / ((px || 12) * 0.54))), out = [], cur = '';
    String(text).split(' ').forEach(function (word) {
      if (cur && (cur + ' ' + word).length > n) { out.push(cur); cur = word; } else { cur = cur ? cur + ' ' + word : word; }
    });
    if (cur) { out.push(cur); }
    return out;
  }
  function wrapText(x, y, text, maxW, attrs, px) {
    var ls = wrapLines(text, maxW, px);
    return '<text x="' + x + '" y="' + y + '" font-size="' + (px || 12) + '" ' + (attrs || '') + '>' + ls.map(function (t, i) { return '<tspan x="' + x + '" dy="' + (i ? 1.2 * (px || 12) : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
  }
  // row labels of a chart with one row per pass or record: up to two lines, right-aligned
  // (a "(…)" note goes on its own line; each row is as tall as its label needs)
  function rowLabels(rows, lw, base) {
    var tops = [], hs = [], y = 0;
    var ls = rows.map(function (r) {
      var t = String(r.label || ''), k = t.indexOf(' (');
      var l = k > 0 && t.length * 6.5 > lw - 10 ? [t.slice(0, k)].concat(wrapLines(t.slice(k + 1), lw - 10, 12)) : wrapLines(t, lw - 10, 12);
      return l.slice(0, 4);
    });
    ls.forEach(function (l) { var h = Math.max(base || 24, 10 + 14 * l.length); tops.push(y); hs.push(h); y += h; });
    return {lines: ls, tops: tops, hs: hs, total: y};
  }
  function rowLabel(lines, x, yMid, soft) {
    var y = yMid + 4 - (lines.length - 1) * 7;
    return '<text x="' + x + '" y="' + y + '" font-size="12" text-anchor="end"' + (soft ? ' class="softtext"' : '') + '>' + lines.map(function (t, i) { return '<tspan x="' + x + '" dy="' + (i ? 14 : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
  }




  // friction from each measured quantity, with the range its measuring error allows








  // the mill's data sheet (SPEC23 package 11): one row per pass, one column per limit; each cell
  // a bar of the room left to the limit (right of the cell's middle line) or how far the pass
  // goes past it (left), a share of the limit capped at 100 %; a dash: not checked
  function limitsGrid(c) {
    var w = Math.min(860, chartWidth()), lw = Math.round(Math.min(200, Math.max(96, w * 0.27)));
    var n = c.columns.length, cw = (w - lw - 6) / Math.max(1, n);
    var rl = rowLabels(c.rows, lw, 30);
    // package 5: column heads at 12 px; where a word of a head does not fit its column (a
    // phone), the heads are numbers and the key under the chart names them (direct labels
    // otherwise)
    var px = 12, narrow = c.columns.some(function (col) { return col.short.split(' ').some(function (wd) { return wd.length * px * 0.56 > cw - 2; }); });
    var hdr = c.columns.map(function (col, j) { return narrow ? [String(j + 1)] : wrapLines(col.short, cw - 2, px); });
    var hh = 8 + 14 * Math.max.apply(null, hdr.map(function (l) { return l.length; }).concat([1]));
    var lg = chartLegend(c, w, 0), top = lg.h + 12 + hh, yb = top + rl.total;
    var s = lg.s, mk = {};
    ['within', 'close', 'outside'].forEach(function (k) { mk[k] = markOf(c, k); });
    c.columns.forEach(function (col, j) {
      var xm = lw + j * cw + cw / 2;
      s += '<text x="' + xm + '" y="' + (lg.h + 20) + '" font-size="' + px + '" text-anchor="middle" class="colhead"' + (narrow ? ' font-weight="700"' : '') + '>' + hdr[j].map(function (t, i) { return '<tspan x="' + xm + '" dy="' + (i ? 14 : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
      // the column's limit line, broken behind the dash of a cell with no value (package 6 fix:
      // never "-|-"); a column where every row has a value keeps one continuous line
      var y0 = top - 4;
      c.rows.forEach(function (r, i) {
        var cell = r.cells[j];
        if (!cell || (cell['class'] !== 'none' && cell['class'] !== 'not_checked')) { return; }
        var yc = top + rl.tops[i] + rl.hs[i] / 2;
        if (yc - 9 > y0) { s += '<line class="tick" x1="' + xm + '" x2="' + xm + '" y1="' + y0 + '" y2="' + (yc - 9) + '"/>'; }
        y0 = yc + 9;
      });
      if (yb > y0) { s += '<line class="tick" x1="' + xm + '" x2="' + xm + '" y1="' + y0 + '" y2="' + yb + '"/>'; }
      if (!narrow || j === 0) { s += '<text x="' + xm + '" y="' + (yb + 14) + '" font-size="12" text-anchor="' + (narrow ? 'start' : 'middle') + '" class="softtext">' + (narrow ? 'middle line: the limit' : 'limit') + '</text>'; }
    });
    c.rows.forEach(function (r, i) {
      var y = top + rl.tops[i] + rl.hs[i] / 2;
      if (i % 2) { s += '<rect class="rowband" x="' + lw + '" y="' + (top + rl.tops[i]) + '" width="' + (w - lw - 6) + '" height="' + rl.hs[i] + '"/>'; }
      s += rowLabel(rl.lines[i], lw - 8, y);
      r.cells.forEach(function (cell, j) {
        var xm = lw + j * cw + cw / 2, half = cw / 2 - 5;
        // a value not formed for this pass (the screw load outside the pass where the bands
        // show) is not checked either: the dash the note under the chart promises, with the
        // reason in its tooltip
        if (cell['class'] === 'not_checked' || cell['class'] === 'none') {
          s += markG(refLine(xm - 7, y, xm + 7, y, 'not_checked'), cell.tip);
          return;
        }
        var m = mk[cell['class']], f = isNum(cell.fraction) ? Math.max(-1, Math.min(1, cell.fraction)) : 0.5;
        var len = Math.max(3, Math.abs(f) * half), bx = f >= 0 ? xm : xm - len;
        var inner = barRect({id: m.id, shape: 'bar', fill: m.shape === 'diamond' ? 'solid' : m.fill, colour: m.colour}, bx, y - 6, len, 12);
        if (cell['class'] === 'close') { inner += glyph(m, xm + len, y); }
        if (isNum(cell.fraction) && cell.fraction < -1) { inner += '<text x="' + (xm - half - 2) + '" y="' + (y + 4) + '" font-size="12" text-anchor="end" class="softtext" aria-hidden="true">‹</text>'; }
        s += markG(inner, cell.tip);
      });
    });
    var xt = xTitle(c, yb + 32, w), kh = 0;
    if (narrow) {
      // the key of the numbered columns, one per line under the chart
      var ky = yb + 32 + xt.h + 6;
      c.columns.forEach(function (col, j) {
        s += wrapText(4, ky + kh, (j + 1) + ': ' + col.short, w - 8, 'class="colkey"');
        kh += wrapLines((j + 1) + ': ' + col.short, w - 8).length * 14.4;
      });
      kh += 6;
    }
    return svgOpen(w, yb + 22 + xt.h + kh, 'Every pass against the mill data sheet: room to each limit') + s + xt.s + '</svg>';
  }


  // SPEC28 package 10: every chart with axes is drawn by the ECharts adapter (06g_echarts.js); the
  // limits grid stays hand-drawn (a table of margin marks, O25)
  function chartSvg(c) {
    if (!c) { return ''; }
    if (c.type === 'limits_grid') { return limitsGrid(c); }
    return '';
  }

  // SPEC30 package 10: a result made with flat rolls says so once: one line, its tooltip a short
  // explanation (the set-up table's notes and the roll-model card)
  function flatLine(f) {
    if (!f) { return ''; }
    return '<p class="flatline small"><span class="mark flatchip" tabindex="0" data-tip="' + esc(f.tip) + '" aria-label="' + esc(f.line + '. ' + f.tip) + '">' + esc(f.line) + '</span></p>';
  }

  // ------------------------------------------------------------------ the one add-on card pattern
  function addonCard(card, fromStart) {
    var h = '<section class="card addon noprint" id="' + card.id + '"><h2>' + esc(card.title) + '</h2>';
    h += '<p class="takeaway-line">' + gloss(card.takeaway) + '</p>' + (card.basis ? '<p class="small soft cbasis">' + esc(card.basis) + '</p>' : '') + flatLine(card.flat_rolls);
    if (card.left_out) {
      return h + (S.run ? '<button type="button" class="btn" data-rerun="' + S.run.id + '" data-profile="detailed">Run in detail</button>' : '') + '</section>';
    }
    // SPEC28 package 9 (T2): the limits grid with its table controls (06f_tables.js)
    // SPEC28 package 10: the card types moved to ECharts are drawn from the card's chart
    // description (06g_echarts.js); the others keep their drawing until their step
    var moved = !!card.chart && ecCardMoved(card.chart) && !!card.chart_description;
    if (card.chart) { CUR_KEY = 'card-' + card.id; h += '<div class="fig' + (moved ? ' ecwide' : '') + '">' + (card.chart.type === 'limits_grid' ? gridBlock(card.chart) : moved ? ecCard(card) : ecNoChart()) + '</div>'; CUR_KEY = null; }
    if (card.lines && card.lines.length) {
      // SPEC26 package 3: per pass the friction used and where it came from, one short line each
      h += '<ul class="flines">' + card.lines.map(function (l) { return '<li><b>' + esc(l.label) + '</b>: ' + esc(l.line) + '</li>'; }).join('') + '</ul>';
    }
    h += '<p class="howto">' + gloss(card.how_to_read) + '</p>' + meaningBlock(card);
    if (card.caveat) { h += '<p class="warnline">' + gloss(card.caveat) + '</p>'; }
    // one fold: the details, then the chart as a list (its text alternative)
    h += '<details class="more"' + (moved ? ' data-ec-cardlist="' + esc(card.id) + '"' + (ecLib() ? '' : ' open') : '') + '><summary>' + (card.details.length ? 'Details, and the chart as a list' : 'The chart as a list') + '</summary>' +
      (card.details.length ? '<ul class="small">' + card.details.map(function (d) { return '<li>' + gloss(d) + '</li>'; }).join('') + '</ul>' : '') +
      (card.details.length ? '<p class="small"><strong>The chart as a list</strong></p>' : '') + '<ul class="small">' + card.text_alternative.map(function (d) { return '<li>' + esc(d) + '</li>'; }).join('') + '</ul></details>';
    return h + '<p class="small soft">' + (card.source_words ? esc(card.source_words) : fromStart ? 'From the starting point: "' + esc(card.group_title) + '" in step 3 is not filled in.' : 'From "' + esc(card.group_title) + '" in step 3.') + '</p></section>';
  }
  // the short "what this means for the mill" block of the roll-model card (at most four lines)
  function meaningBlock(card) {
    if (!card.meaning || !card.meaning.length) { return ''; }
    return '<div class="meaning"><p class="meaning-h">What this means for the mill</p><ul>' + card.meaning.map(function (m) { return '<li>' + esc(m) + '</li>'; }).join('') + '</ul></div>';
  }
  function addonCards(sum) {
    var cards = sum.addon_cards || [], by = {};
    cards.forEach(function (c) { by[c.id] = c; });
    // a group the person did not fill in, whose cards show because the starting point carries
    // the data, comes after what they added and says where it comes from
    var h = addonSplit(sum).added.concat(addonSplit(sum).start).map(function (sec) {
      var open = S.openSections && S.openSections[sec.group], start = sec.in_use === false;
      // SPEC28 5.2: each card is drawn on its own; one that fails is a small card in its place,
      // and the closed heading says so
      var failed = 0, cardsHtml = sec.cards.map(function (id) {
        var c = by[id];
        try { return addonCard(c, start); } catch (err) { CUR_KEY = null; failed += 1; return partFailed(c && c.title ? c.title : id, err); }
      }).join('');
      return '<details class="addon-section card noprint' + (start ? ' from-start' : '') + '" id="sec-' + sec.group + '" data-section="' + sec.group + '"' + (open ? ' open' : '') + '><summary><span class="s-title">' + esc(sec.title) + '</span> <span class="small soft">' +
        sec.cards.length + (sec.cards.length === 1 ? ' card' : ' cards') + (start ? ' · from the starting point' : '') + '</span>' +
        (failed ? '<span class="s-fail">' + (failed === 1 ? 'One card' : failed + ' cards') + ' could not be drawn</span>' : '') + '<span class="s-line">' + esc(sec.summary) + '</span></summary>' +
        cardsHtml + '</details>';
    }).join('');
    // interface review package 2 (A8): what more can be added, as one closed fold
    var mg = sum.addon_more && sum.addon_more.groups;
    if (mg && mg.length) {
      h += '<details class="more quietline noprint" data-more-add="1"><summary>More you can add (' + mg.length + ')</summary><p class="small">Each adds its card to the result when you fill it in under "Add what else you have" in step 3.</p><ul class="small">' +
        mg.map(function (g) { return '<li><b>' + esc(g.title) + '</b>' + (g.in_use ? ' (further choices)' : '') + ': ' + esc(g.what.join('; ')) + '</li>'; }).join('') + '</ul></details>';
    } else if (sum.addon_more && sum.addon_more.text) { h += '<p class="small soft quietline noprint">' + esc(sum.addon_more.text) + '</p>'; }
    return h;
  }

  // the headings of the add-on cards: those of the groups the person filled in, and those shown
  // only because the starting point carries the data (``in_use`` false; a summary stored before
  // the key existed counts every heading as added)
  function addonSplit(sum) {
    var secs = sum.addon_sections || [];
    return {added: secs.filter(function (s) { return s.in_use !== false; }), start: secs.filter(function (s) { return s.in_use === false; })};
  }
  // the index near the top: one link per heading (nothing when there is no heading), under
  // "From what you added" and, apart from it, "From the starting point"
  function addonIndex(sum) {
    var sp = addonSplit(sum);
    function links(secs) {
      return secs.map(function (sec) { return '<a href="#sec-' + sec.group + '" data-open-section="' + sec.group + '">' + esc(sec.title) + '</a>'; }).join('<span class="sep" aria-hidden="true"> · </span>');
    }
    if (!sp.added.length && !sp.start.length) { return ''; }
    return '<nav class="addon-index noprint" aria-label="The add-on cards">' +
      (sp.added.length ? '<p class="ai-row"><span class="small">From what you added:</span> ' + links(sp.added) + '</p>' : '') +
      (sp.start.length ? '<p class="ai-row"><span class="small">From the starting point:</span> ' + links(sp.start) + '</p>' : '') + '</nav>';
  }

  // ------------------------------------------------------------------ the add-on area of step 3
  function addonStatusHtml(gid) {
    var st = (model().addons || {})[gid] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '">' + (st.filled ? '<span aria-hidden="true">●</span> ' : '<span aria-hidden="true">○</span> ') + esc(st.summary) + '</span>';
  }
  function addonClearHtml(gid) {
    var st = (model().addons || {})[gid] || {}, g = M.addon_groups.filter(function (x) { return x.id === gid; })[0];
    return st.filled && g ? '<button type="button" class="btn link g-clear" data-clear-group="' + gid + '" aria-label="Clear ' + esc(g.title) + '">Clear</button>' : '';
  }
  function addonCountHtml() {
    var a = model().addons || {}, n = Object.keys(a).filter(function (k) { return a[k].filled; }).length;
    return n ? n + ' of ' + M.addon_groups.length + ' in use' : 'none in use';
  }
  function addonArea() {
    resetGloss();
    var open = S.openMore && S.openMore.addons;
    var h = '<details class="addons" data-more="addons"' + (open ? ' open' : '') + '><summary><span class="a-title">Add what else you have (optional)</span> <span class="small soft" data-view="addoncount">' + addonCountHtml() + '</span></summary>' +
      '<p class="howto">A flatness roll, a gauge, a scan, pass records, oil data, or a model choice: each adds what it would show to the result. None of them changes the shortlist unless a model choice says so.</p><ul class="groups">';
    M.addon_groups.forEach(function (g) {
      var moved = isSetup() ? setupMoved() : [];
      var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && shown(q) && visible(q) && moved.indexOf(q.id) < 0; });
      // plain sub-headings of a long group: a divider before the first shown question of each part
      var sub = {};
      (g.subheadings || []).forEach(function (sh) {
        var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
        if (first) { sub[first.id] = sh.title; }
      });
      var gopen = S.openGroups && S.openGroups[g.id];
      h += '<li class="addon-group"><details data-group="' + g.id + '"' + (gopen ? ' open' : '') + '><summary><span class="g-title">' + esc(g.title) + '</span><span data-view="addon:' + g.id + '">' + addonStatusHtml(g.id) + '</span></summary>' +
        '<p class="help">' + gloss(g.help) + '</p>' + (g.id === 'roll_drawings' ? '<div data-view="rolloutline">' + VIEWS.rolloutline() + '</div>' : '') + qs.map(function (q) { return (sub[q.id] ? '<p class="subhead" data-subhead="' + esc(sub[q.id]) + '">' + esc(sub[q.id]) + '</p>' : '') + renderQ(q); }).join('') +
        '</details><span data-view="addonclear:' + g.id + '">' + addonClearHtml(g.id) + '</span></li>';
    });
    return h + '</ul></details>';
  }
  function clearGroup(gid) {
    var g = M.addon_groups.filter(function (x) { return x.id === gid; })[0];
    if (!g) { return; }
    g.questions.forEach(function (id) {
      var q = Q[id]; if (!q) { return; }
      if (q.origin_tracked) { S.answers.values[id] = clone(pv(id)); S.answers.origins[id] = 'preset'; }
      else { S.answers.values[id] = null; }
      S.touched[id] = true;
    });
    touch(); render(); checkNow().catch(pageFailed);
    announce(g.title + ': cleared');
  }
  // ------------------------------------------------------------------ the set-up path (SPEC24 package 10)
  // Words, order and status marks are the report's set-up part, sent by band_plain; the page
  // draws every bar from the numbers of its own label (L17) and never computes a margin.
  // issue 99: the header is the same on every screen (the app's name, its subtitle and one
  // standing line true for both ways in; each result carries its own statement); the tab's
  // title says which way in is open
  var TITLE_WAY = {front: '', causes: 'Find causes - ', setup: 'Set-up check - '};
  function setTopbar(kind) {
    var k = kind || (S.view === 'front' ? 'front' : way());
    S.titleKind = TITLE_WAY[k] === undefined ? 'causes' : k;       // issue 95 (rank 2): 'faults' is titled as causes
    paintTitle();
  }
  // interface review package 3: "Done - ..." in the tab title until a finished run is opened
  function paintTitle() { document.title = (S.doneRun ? 'Done - ' : '') + TITLE_WAY[S.titleKind || 'front'] + M.engine.app.name; }
  // the status marks of the report (one mark per kind; the words beside it carry the meaning)
  var SC_MARK = {
    within: '<circle cx="6" cy="6" r="5"/><path d="M3.3 6.2l1.9 1.9 3.6-3.9" class="k"/>',
    close: '<path d="M6 1 11 10.6H1z"/>',
    outside: '<rect x="1" y="1" width="10" height="10" rx="1.5"/><path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>',
    depends: '<circle cx="6" cy="6" r="4.8" class="o"/><path d="M6 1.2a4.8 4.8 0 0 1 0 9.6z"/>',
    state: '<circle cx="6" cy="6" r="4.6" class="o"/><circle cx="6" cy="6" r="1.7"/>',
    not_assessed: '<circle cx="6" cy="6" r="4.6" class="o"/><path d="M3.4 6h5.2" class="k2"/>',
    no_comparison: '<circle cx="6" cy="6" r="4.6" class="o d"/>'};
  var SC_WMARK = {'w-end': '<path d="M1 6h7" class="k3"/><path d="M9 1.5v9" class="k3"/>',
    'w-free': '<path d="M1 6h8.5" class="k3"/><path d="M8 3l3 3-3 3" class="k3"/>',
    'w-gap': '<path d="M1 6h2.5M5 6h2M8.5 6h2.5" class="k3"/>',
    'w-none': '<circle cx="6" cy="6" r="4.6" class="o d"/>',
    'w-bracket': '<path d="M1 6h4" class="k3"/><path d="M6 6h5" class="k3 dd"/><path d="M5.5 2.5v7M11 2.5v7" class="k2"/>',
    'w-out': '<rect x="1" y="1" width="10" height="10" rx="1.5"/><path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>'};
  function scMark(kind, marks) { return '<svg class="mk" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">' + (marks || SC_MARK)[kind] + '</svg>'; }
  function chip(kind, words) { return '<span class="st k-' + esc(kind) + '">' + scMark(kind) + esc(words) + '</span>'; }
  function wchip(mark, words) { return '<span class="ws ' + esc(mark) + '">' + scMark(mark, SC_WMARK) + esc(words) + '</span>'; }

  // ------------------------------------------------------------------ inputs of the set-up path
  function setupMoved() {
    // questions of the new group that belong to another add-on group (the pinhole order): shown
    // in the new group on this path only
    return M.setup_addon_groups[0].questions.filter(function (id) { return Q[id] && Q[id].addon_group !== 'product_targets'; });
  }
  function setupLineHtml() {
    var st = (model().setup || {}).product_targets || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  function setupGroupArea() {
    var g = M.setup_addon_groups[0];
    var open = S.openMore && S.openMore.setup_targets;
    var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && !q.show_rule && visible(q); });
    return '<details class="addons setup-targets" data-more="setup_targets"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
      '</span> <span data-view="setupline">' + setupLineHtml() + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
      qsHtml(qs, setupSubheads(qs)) + '<div data-aftermill="1">' + afterMillQs() + '</div></details>';
  }
  function setupSubheads(qs) {
    var sub = {};
    (M.setup_addon_groups[0].subheadings || []).forEach(function (sh) {
      var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
      if (first) { sub[first.id] = sh.title; }
    });
    return sub;
  }
  // issue 95 rank 9: what follows after the mill, asked only for the products it applies to; drawn
  // again when the temper changes (the product draws the whole step again)
  function afterMillQs() {
    var qs = M.setup_addon_groups[0].questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && q.show_rule && visible(q); });
    return qs.length ? qsHtml(qs, setupSubheads(qs)) : '';
  }
  function refreshAfterMill() { var box = app.querySelector('[data-aftermill]'); if (box) { box.innerHTML = afterMillQs(); markErrors(); } }
  function tclassView() {
    var m = model().setup || {}, cs = m.thickness_classes || [], v = val('thickness_class');
    if (!m.product) { return '<p class="small soft">Choose the product under "What are you rolling?" first: the classes come from it.</p>'; }
    if (!cs.length) { return '<p class="small soft">The catalogue gives no thickness tolerance class with a number for this product; enter your own tolerance below if the order has one.</p>'; }
    var known = cs.some(function (c) { return c.name === v; });
    return '<select id="f-in-thickness_class" data-select="thickness_class" aria-describedby="f-h-thickness_class"><option value="null">Don\'t know: ' + (cs.some(function (c) { return c.standard_default; }) ? 'the standard\'s ordinary class' : 'the tightest class that applies') + '</option>' +
      cs.map(function (c) {
        // interface review B5: standard, class and tolerance only (where it was read stays in
        // the report and the result's source line)
        var lab = c.name + (c.plus_minus ? ' (' + c.plus_minus + (c.gauges ? ', ' + c.gauges : '') + ')' : '');
        return '<option value="' + esc(JSON.stringify(c.name)) + '"' + (c.name === v ? ' selected' : '') + '>' + esc(lab) + '</option>';
      }).join('') + (v && !known ? '<option value="' + esc(JSON.stringify(v)) + '" selected>' + esc(v) + ' (not a class of this product)</option>' : '') + '</select>';
  }
  function setupSideText(sd) {
    var parts = [], prod = sd.product, pname = '';
    if (prod) { M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === prod) { pname = p.name; } }); }); }
    parts.push(pname ? 'Product: ' + pname + '.' : 'Product: not chosen yet (needed).');
    var r = model().route, n = r && r.rows ? r.rows.length : 0;
    if (isPropose()) { parts.push('Route: proposed by the tool' + (n ? '; your ' + n + ' pass' + (n > 1 ? 'es' : '') + ' set beside it' + routeCounts(r) : '') + '.'); }
    else { parts.push(n ? 'Route: ' + n + ' pass' + (n > 1 ? 'es' : '') + ' entered' + routeCounts(r) + '.' : 'Route: the pass under study alone.'); }
    if (r && r.extra_time) { parts.push(r.extra_time); }
    var g = sd.exit_gauge, sp = sd.exit_speed;
    parts.push('Pass under study: ' + (isNum(g) ? (g < 1000 ? sig(g, 3) + ' µm' : sig(g / 1000, 3) + ' mm') : 'gauge not set') + (isNum(sp) ? ' at ' + sig(sp, 3) + ' m/min' : '') + '.');
    var st = (model().setup || {}).product_targets;
    parts.push('What the product must meet: ' + (st ? st.summary : 'not filled in') + '.');
    var cr = (model().setup || {}).coil_run;
    if (cr) { parts.push('How a coil is run: ' + cr.summary + '.'); }
    // the phone hides the line beside the run button: what the run will include is said here too
    var rd = (model().setup || {}).along_coil_ready;
    if (rd) { parts.push(rd.replace(/^It includes/, 'The run includes')); }
    // SPEC27 package 7: a proposal of the passes, and what it adds to the run
    var rr = (model().setup || {}).recipe_ready;
    if (rr) { parts.push(rr.replace(/^It proposes/, 'The run proposes')); }
    parts.push((sd.starting_point || preset().label) + (sd.measured || sd.estimated ? ', ' + sd.measured + ' value' + (sd.measured === 1 ? '' : 's') + ' measured, ' + sd.estimated + ' estimated' : ', no values of your own yet') + (sd.own_mill ? ' (marked as your mill)' : '') + '.');
    return parts;
  }

  // SPEC26 A3 (d): the passes on a logged force and those with an estimated flow stress, counted
  // apart from the person's own values
  function routeCounts(r) {
    var p = [];
    if (r && r.logged_force) { p.push(r.logged_force + ' on a logged roll force'); }
    if (r && r.estimated) { p.push(r.estimated + ' with an estimated flow stress (not your mill\'s value)'); }
    return p.length ? ', ' + p.join(', ') : '';
  }

  // ------------------------------------------------------------------ the margin bar
  // the margin as a share of its limit: the middle line is the limit, to the right the room left,
  // to the left how far the value is past it, clipped at the whole limit ("‹" / "›" beyond);
  // two estimates: solid where both are, light where only one reaches
  var MB = {w: 200, h: 20, mid: 100, k: 88};
  function marginBar(row) {
    var b = row.bar;
    if (!b) { return '<span class="nobar small soft">' + (row.class_id === 'roll_kiss' ? 'no share of the limit: a bending setting' : ['no_comparison', 'not_assessed'].indexOf(row.kind) >= 0 ? 'not compared' : 'no share: in its own unit only') + '</span>'; }
    function X(f) { return MB.mid + f * MB.k; }
    var near = Math.abs(b.lo) < Math.abs(b.hi) ? b.lo : b.hi, far = near === b.lo ? b.hi : b.lo;
    var s = '<svg class="mbar2" viewBox="0 0 ' + MB.w + ' ' + MB.h + '" preserveAspectRatio="xMinYMid meet" role="img" aria-label="' + esc(row.tip) + '">';
    s += '<rect class="trk" x="' + (MB.mid - MB.k) + '" y="8" width="' + (2 * MB.k) + '" height="4"/>';
    if (b.lo < 0 && b.hi > 0) {
      // the limit lies between the estimates: one light bar across it
      s += '<rect class="seg2 k-' + row.kind + '" x="' + X(b.lo).toFixed(1) + '" y="4" width="' + (X(b.hi) - X(b.lo)).toFixed(1) + '" height="12" data-lo="' + b.lo + '" data-hi="' + b.hi + '"/>';
    } else {
      var a = Math.min(X(0), X(near)), w = Math.abs(X(near) - X(0));
      if (w < 3) { a = near < 0 ? X(0) - 3 : X(0); w = 3; }       // a margin at or near zero stays visible
      s += '<rect class="seg k-' + row.kind + '" x="' + a.toFixed(1) + '" y="4" width="' + w.toFixed(1) + '" height="12" data-lo="' + b.lo + '" data-hi="' + b.hi + '"/>';
      if (far !== near) { var a2 = Math.min(X(near), X(far)); s += '<rect class="seg2 k-' + row.kind + '" x="' + a2.toFixed(1) + '" y="4" width="' + Math.abs(X(far) - X(near)).toFixed(1) + '" height="12"/>'; }
    }
    if (b.beyond_lo) { s += '<text x="1" y="15" font-size="13" class="beyond">‹</text>'; }
    if (b.beyond_hi) { s += '<text x="' + (MB.w - 8) + '" y="15" font-size="13" class="beyond">›</text>'; }
    return s + '<path class="lim" d="M' + MB.mid + ' 0V' + MB.h + '"/></svg>';
  }

  // SPEC26 A5 (c): a row whose status differs between the two ends of the friction range shows
  // both ends as two short lines in place of one bar
  function endsHtml(r) {
    return '<div class="ends2">' + r.ends.map(function (e) { return '<p>' + chip(e.kind, '') + '<span>' + esc(e.text) + '</span></p>'; }).join('') + '</div>';
  }
  // SPEC30 package 11: a strip temperature read after the waits entered says so beside its value
  function waitsTag(r) {
    return r.with_waits ? ' <span class="tag wwait mark" tabindex="0" data-tip="' + esc(r.with_waits.tip) + '">after your waits</span>' : '';
  }
  // SPEC30 package 12: the thickness row of a strip off the barrel centre says why its estimate
  // with the rolls touching is missing (a short tag, the reason as its tooltip)
  function offCentreTag(r) {
    return r.off_centre ? ' <span class="tag wwait mark" tabindex="0" data-tip="' + esc(r.off_centre.tip) + '">' + esc(r.off_centre.words) + '</span>' : '';
  }
  // SPEC30 package 12: one line under the table, the one-sided part the rows do not hold (the
  // full-length roll model's facts of the pass; its tooltip the full sentence); in the whole-route
  // view the last checked pass's, named. For a symmetric entered header, one line that there is
  // none (no place named).
  function oneSidedHtml(v, p) {
    var o = v.one_sided;
    if (!o) { return ''; }
    var x = o, name = '';
    if (o.kind !== 'symmetric') {
      var id = p ? p.pass_id : (v.passes.filter(function (q) { return q.label === v.default_pass; })[0] || {}).pass_id;
      x = (o.passes || []).filter(function (q) { return q.pass_id === id; })[0];
      if (!x) { return ''; }
      name = p ? '' : x.short + ': ';
    }
    return '<p class="onesided small"><span class="mark oschip" tabindex="0" data-tip="' + esc(x.tip) + '" aria-label="' + esc(name + x.line + '. ' + x.tip) + '">' + esc(name + x.line) + '</span></p>';
  }
  // issue 88, family 3: a row is one line (what is checked, the bar, the value against the limit
  // with its origin, the status); the full words, both estimates and the source are in its fold
  function rowFullHtml(r) {
    var og = r.origin_words ? ' <span class="og og-' + esc(r.origin) + '" title="' + esc(r.source) + '">' + esc(r.origin_words) + '</span>' : '';
    return '<div class="rfull"><p>' + chip(r.kind, r.status_words) + ' <b>' + esc(r.name) + '</b></p><p>' +
      (r.value ? esc(r.value) + ' <span class="soft">' + (r.short && r.short.joint === 'beside' ? 'beside' : 'against') + '</span> ' : '<span class="soft">limit</span> ') + esc(r.limit) + og + '</p>' +
      (r.margin ? '<p>' + esc(r.margin) + '</p>' : '') + (r.condition ? '<p>' + esc(r.condition) + '</p>' : '') + '</div>';
  }
  function rowHtml(r) {
    // a result stored before revision 11 has no short line: its own words
    var s = r.short || {name: r.name, value: r.value, joint: r.value ? 'against' : 'limit', limit: r.limit, origin: r.origin_words, note: '', status: r.status_words, tag: '', units: ''};
    var ends = r.ends && r.ends.length, key = 'row:' + (r.pass_id || 'route') + ':' + r.id;
    var basis = [s.origin, s.note].filter(Boolean).join(', ');
    return '<li class="srow r-' + r.kind + (ends ? ' r-ends' : '') + '"' + m3dsRowMark(r) + '><div class="s1">' + chip(r.kind, s.status) + ' <span class="nm">' + esc(s.name) + '</span>' + (r.closest ? ' <span class="tag">closest on this pass</span>' : '') +
      (r.rests ? ' <span class="tag rests">rests on the flow stress</span>' : '') + (r.thin && r.thin.tag ? ' <span class="tag">' + esc(r.thin.tag) + '</span>' : '') + (s.tag ? ' <span class="tag">' + esc(s.tag) + '</span>' : '') + '</div>' +
      '<div class="s2 mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + (ends ? '<span class="nobar small soft">both ends in details</span>' : marginBar(r)) + '</div>' +
      '<div class="s3">' + (s.value ? '<span class="vl">' + esc(s.value) + '</span>' + waitsTag(r) + offCentreTag(r) : '') + (s.joint ? ' <span class="soft">' + esc(s.joint) + '</span> <span class="lm">' + esc(s.limit) + '</span>' : '') +
      (basis ? ' <span class="og og-' + esc(r.origin) + '" title="' + esc(r.source) + '">(' + esc(basis) + ')</span>' : '') + '</div>' +
      '<details class="rdet" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>details<span class="sr">: ' + esc(r.name) + '</span></summary>' +
      rowFullHtml(r) + (ends ? endsHtml(r) : '') + (s.units ? '<p>' + esc(s.units) + '</p>' : '') +
      thinRowHtml(r.thin, r.pass_id) + noiseHtml(r.noise) +          // SPEC29 package 18 (06h_thin.js)
      r.details.map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details></li>';
  }
  // SPEC26 3.3: the friction of the pass in one short line, the line on what the logged force
  // holds, the full sentences behind details
  function frictionHtml(f) {
    if (!f) { return ''; }
    return '<div class="fric' + (f.range ? ' frange' : '') + '"><p class="fl1">' + esc(f.line) + '</p>' + (f.held ? '<p class="fl2">' + esc(f.held) + '</p>' : '') +
      (f.details.length ? '<details class="rdet"><summary>how this friction was found</summary>' + f.details.map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details>' : '') + '</div>';
  }
  function cannotSayHtml(list, label) {
    if (!list.length) { return ''; }
    return '<div class="cannot"><p class="small soft">' + esc(label) + '</p>' + list.map(function (c) {
      return '<details class="cs"><summary>' + chip(c.kind, '') + esc(c.text) + '</summary><ul class="small">' + c.items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>';
    }).join('') + '</div>';
  }
  function countsHtml(cs) {
    return cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0; })
      .map(function (c) { return '<span class="cnt k-' + c.kind + '">' + scMark(c.kind) + c.count + '</span>'; }).join('');
  }
  // the counts of a pass in words, the same kinds as its marks (the counts' own short status
  // words: "7 within, 1 close, 3 outside")
  function countsWords(cs) {
    var parts = cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0 && c.count; })
      .map(function (c) { return c.count + ' ' + c.words; });
    return parts.length ? parts.join(', ') : 'no row within, close to or outside a limit';
  }
  function passCard(v) {
    // SPEC28 package 9 (A4): the card shows the passes one at a time (today's card), the whole
    // route (checks as rows, passes as columns), or both, as the person chose; its table
    // controls are those RESULT_CONTROLS lists for "limits" (06f_tables.js)
    var view = limitsView(v);
    TBL.limits = {draw: function () { return passCard(v); }, act: function (a, val, el) { return limitsAct(v, a, val, el); },
      copy: function (el) { limitsCopy(v, el); }, csv: function (el) { limitsCsv(v, el); }, say: function () { return limitsSay(v); }};
    var h = '<section class="card setup-card" id="setup-table" data-table="limits"><h2>' + (view === 'pass' ? 'How close each limit is, pass by pass' : 'How close each limit is') + '</h2>' +
      viewSwitch(v, view) + (v.rows_caveat ? '<p class="small soft rowscav">' + esc(v.rows_caveat) + '</p>' : '') + howTo(v.how_to_read, v.how_to_read_points, 'limits', 'How close each limit is') + flatLine(v.flat_rolls) + limitsTools(v, view) + limitsActive(v) + pinLine(v);
    if (view === 'pass') { h += passPart(v); }
    else if (view === 'route') { h += routePart(v, true) + oneSidedHtml(v, null); }
    else if (!narrowView()) { h += '<h3 class="vhead">The whole route</h3>' + routePart(v, false) + '<h3 class="vhead">Pass by pass</h3>' + passPart(v); }
    else { h += limitsTabs() + '<div id="vpanel" role="tabpanel" aria-labelledby="vtab-' + (S.limitsTab === 'pass' ? 'pass' : 'route') + '">' + (S.limitsTab === 'pass' ? passPart(v) : routePart(v, false) + oneSidedHtml(v, null)) + '</div>'; }
    return h + (v.computed_limits.length ? '<details class="more"><summary>Closest to a limit the tool computes itself (' + v.computed_limits.length + '): screening numbers, read apart</summary><p class="small">These limits are results of the tool\'s own models, not published or entered limits.</p><ul class="small">' +
        v.computed_limits.map(function (x) { return '<li>' + chip(x.kind, x.status_words) + ' <b>' + esc(x.short) + '</b>: ' + esc(x.text) + '</li>'; }).join('') + '</ul></details>' : '') +
      '<details class="more"><summary>How to read the two estimates, and how this check was made</summary><ul class="small">' +
      v.estimates.map(function (e) { return '<li>“' + esc(e.name) + '”: the roll model with ' + esc(e.what) + '.</li>'; }).join('') +
      '<li>' + esc(v.gauge_note) + '</li>' + v.notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + v.limitations.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details></section>';
  }
  // the passes one at a time: the switcher and the selected pass's rows (today's card body)
  function passPart(v) {
    var sel = S.setupPass && v.passes.some(function (p) { return p.label === S.setupPass; }) ? S.setupPass : v.default_pass;
    var p = v.passes.filter(function (x) { return x.label === sel; })[0] || v.passes[v.passes.length - 1];
    if (!p) { return ''; }
    var pinOn = ctrlOn('limits', 'pin_pass');
    // the switcher: the route's passes in rolling order, each with the counts of its rows by kind
    // interface review package 5 (B1, E4): real tabs (the arrow keys, Home and End move between
    // them; the selected one is the tab stop), each named with its counts in the page's own
    // status words, which are its tooltip too ("7 within, 1 close, 3 outside")
    var tabs = '<div class="passtabs" role="tablist" aria-label="Checked passes">' + v.passes.map(function (x, i) {
      var on = x.label === p.label, cw = countsWords(x.counts), pin = pinOn && S.ix.pass && S.ix.pass === x.pass_id;
      return '<button type="button" role="tab" id="ptab-' + i + '" aria-controls="passpanel" tabindex="' + (on ? '0' : '-1') + '" aria-selected="' + (on ? 'true' : 'false') + '" data-pass="' + esc(x.label) + '" class="ptab' + (on ? ' on' : '') + (pin ? ' pinned' : '') + '"' +
        ' title="' + esc(x.short + ': ' + cw) + '" aria-label="' + esc(x.short + (x.is_case_pass ? ' (pass under study)' : '') + (pin ? ' (pinned)' : '') + ': ' + cw) + '">' +
        '<span class="pt">' + esc(x.short) + '</span>' +
        '<span class="pc" aria-hidden="true">' + countsHtml(x.counts) + '</span></button>';
    }).join('') + '</div>';
    var selIx = v.passes.indexOf(p);
    return tabs + '<div class="passbody" role="tabpanel" id="passpanel" aria-labelledby="ptab-' + selIx + '">' + passBodyHtml(v, p) + '</div>';
  }
  function passBodyHtml(v, p) {
    var body = '<h3 class="pname">' + esc(p.pass_name) + (p.is_case_pass ? ' <span class="tag">pass under study</span>' : '') + (p.is_last ? ' <span class="tag">last checked pass</span>' : '') + '</h3>';
    if (p.doubtful) { body += '<p class="banner">' + esc(p.doubtful) + '</p>'; }
    body += frictionHtml(p.friction);
    // issue 88: the row below carries the tag "closest on this pass"; its sentence is one click away
    body += p.closest ? '<details class="more small closestfull" data-more="closest"' + (S.openMore && S.openMore.closest ? ' open' : '') + '><summary>The closest check on this pass, in full</summary><p class="takeaway-line">' + chip(p.closest.kind, p.closest.words) + ' ' + esc(p.closest.text) + '</p></details>' : p.not_calculated ? '<p>Not calculated: ' + esc(p.not_checked) + '. Only the rows that need no roll-gap result are shown.</p>' :
      '<p>No row of this pass has a margin against an entered or published limit.</p>';
    body += '<div class="scalehead" aria-hidden="true"><span></span><span class="scl"><span>← past the limit</span><span>| limit</span><span>room left →</span></span><span></span><span></span></div>';
    // SPEC28 package 9: the rows after the filter and the sort of the table tools (the groups
    // stay unless the rows are sorted: then one list, closest margin first)
    if (limitsSorted()) {
      var all = []; p.groups.forEach(function (g) { all = all.concat(g.rows); });
      var rs = limitsRows(all);
      body += rs.length ? '<ul class="srows">' + rs.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : '';
    } else {
      body += p.groups.map(function (g) { var rs = limitsRows(g.rows); return rs.length ? '<h4 class="grp">' + esc(g.title) + '</h4><ul class="srows">' + rs.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : ''; }).join('');
    }
    if (limitsFiltered() && !p.groups.some(function (g) { return limitsRows(g.rows).length; })) { body += '<p class="small soft">No row of this pass is of the kind chosen.</p>'; }
    if (p.is_last && v.route_rows.length) {
      var rr = limitsRows(v.route_rows);
      if (rr.length) { body += '<h4 class="grp">The route and the final gauge</h4><ul class="srows">' + rr.map(function (r) { return rowHtml(r); }).join('') + '</ul>'; }
    }
    body += oneSidedHtml(v, p);              // SPEC30 package 12: the one-sided part of this pass
    body += thinApartHtml(p);                // SPEC29 package 18: a folded row's thin and noise lines
    body += cannotSayHtml(p.cannot_say, 'The tool cannot say more on this pass about:');
    if (p.is_last) { body += cannotSayHtml(v.route_cannot_say, 'For the route and the final gauge:'); }
    body += breakPassHtml(v, p);             // issue 95: the strip break indicators (06k_breaks.js)
    body += outputPassHtml(v, p);            // issue 95: output and drive energy (06l_output.js)
    body += afterMillPassHtml(v, p);         // issue 95: coating and final anneal (06m_aftermill.js)
    return body;
  }

  function setupTop(sum, run) {
    var v = sum.setup_view;
    var rt = v.route;
    // issue 88: at most 90 words: what was checked, the closest check of the last pass (said here
    // once), how many passes are within, close and outside, what this is and is not, and what
    // stands in for a trust level; every other text of the card is in its fold
    var h = '<div class="firstscreen"><section class="card setup-top headcard"><p class="eyebrow">Set-up check</p><h2>' + esc(v.scope_short ? v.product.name.split(' (')[0] : v.product.name) + '</h2>', more = '';
    if (v.scope_short && v.product.name.indexOf(' (') > 0) { more += '<p>' + esc(v.product.name) + '</p>'; }
    // the banners: the condition on the card, the full sentence in the fold; a card with a banner
    // keeps its budget by putting its counts there too
    var banner = v.scope_sentence || v.doubled_sentence;
    [[v.scope_short, v.scope_sentence], [v.doubled_short, v.doubled_sentence]].forEach(function (b) {
      if (!b[1]) { return; }
      h += '<p class="banner">' + esc(b[0] || b[1]) + '</p>';
      if (b[0] && b[0] !== b[1]) { more += '<p>' + esc(b[1]) + '</p>'; }
    });
    if (v.estimate_note) { more += '<div class="banner estbanner"><p>' + esc(v.estimate_note.text) + '</p>' + (v.estimate_note.thickness ? '<p>' + esc(v.estimate_note.thickness) + '</p>' : '') + '</div>'; }
    // interface review package 2 (finding 7, B3): one short sentence in bold, its conditions on
    // the line below; the full sentence stays in the report and in the table's row
    h += '<p class="headline-s text">' + chip(v.headline.kind, '') + esc(v.headline.short || v.headline.text) + '</p>';
    if (v.headline.short && (v.headline.conditions || v.default_pass)) { h += '<p class="cond hcond">' + esc((v.default_pass ? 'last checked pass' : '') + (v.default_pass && v.headline.conditions ? ', ' : '') + (v.headline.conditions || '')) + '</p>'; }
    if (v.closest_counts) {
      var counts = '<p class="also">' + esc(v.closest_counts) + '</p>';
      if (banner) { more += counts; } else { h += counts; }
    }
    h += '<p class="stmt">' + esc(v.statement) + '</p>';
    if (v.headline.route_note) { more += '<p>' + esc(v.headline.route_note) + '</p>'; }
    var routeText = 'Route: ' + esc(rt.shorts.join(' → ') || 'the pass under study') + (rt.case_pass ? ' (pass under study: ' + esc(rt.case_pass) + ')' : '') + '. Checked: ' + esc(rt.checked.join(', ')) + '.' +
      (rt.left_out.length ? ' Left out, not on this route: ' + esc(rt.left_out.join(', ')) + '.' : '') + (rt.doubled_words ? ' ' + esc(rt.doubled_words) : '') + ' The route: ' + esc(rt.rule) + '.';
    h += rt.line ? '<details class="route rtl small"><summary>' + esc(rt.line) + '</summary><p>' + routeText + '</p></details>' : '<p class="route small">' + routeText + '</p>';
    if (v.trust_line) { h += '<p class="trustline">' + esc(v.scope_short ? v.trust_short : v.trust_line) + ' <a class="noprint" href="#trust" data-jump="trust">Notes</a></p>'; }
    if (v.scope_short && v.trust_short !== v.trust_line) { more += '<p>' + esc(v.trust_line) + '</p>'; }
    if (sum.status_words && sum.status_words !== v.statement) { more += '<p>' + esc(sum.status_words) + '</p>'; }   // the report's sentence
    more += profileLine(sum, run);
    h += moreAbout(more) + '</section>';
    // the passes' marks, with one line on what they are; every row in the same form, the pass the headline names too
    h += '<section class="card passmarks"><h2>Closest entered or published limit, per checked pass</h2>' + (v.marks_line ? '<p class="small">' + esc(v.marks_line) + '</p>' : '') +
      '<ul class="sum">' + v.passes.map(function (p) {
      return '<li>' + (p.closest ? chip(p.closest.kind, p.closest.words) + '<button type="button" class="btn link" data-pass="' + esc(p.label) + '" data-goto-table="1">' + esc(p.short) + '</button> ' +
          esc(p.closest.name) + (p.closest.margin ? ': ' + esc(p.closest.margin) : '') :
        p.not_checked ? chip('no_comparison', p.not_calculated ? 'not calculated' : 'not checked') + esc(p.short) + ': ' + esc(p.not_checked) :
        chip('no_comparison', 'no margin') + esc(p.short) + ': no row has a margin against an entered or published limit') +
        (p.friction && !v.friction_line ? '<span class="fcompact">friction ' + esc(p.friction.compact) + '</span>' : '') + '</li>';
    }).join('') + '</ul>' + (v.friction_line ? '<p class="fcompact fcall">' + esc(v.friction_line) + '</p>' : '') +
      '<details class="marks small"><summary>What the marks mean</summary><p class="legend2">' + v.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p></details></section></div>';
    return h;
  }

  // ------------------------------------------------------------------ Part B
  function offerCard(sum, run) {
    var o = sum.sensitivity_offer;
    if (!o) { return ''; }
    // its run already exists (newest first): computed, or being computed; linked, not offered
    var done = (S.sensRuns || []).filter(function (r) { return r.status === 'done'; })[0];
    var going = (S.sensRuns || []).filter(function (r) { return r.status === 'queued' || r.status === 'running'; })[0];
    if (done || going) {
      return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
        '<p class="takeaway-line">' + (done ? 'Computed: it is its own run, made from this one.' : 'Being computed now, as its own run made from this one.') + '</p>' +
        '<p><button type="button" class="btn primary" data-open-run="' + esc((done || going).id) + '">' + (done ? 'Open "What moves it"' : 'Show its progress') + '</button></p></section>';
    }
    if (o.short) {
      return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
        '<p class="takeaway-line">Not computed yet. ' + esc(o.short) + '</p>' +
        '<p><button type="button" class="btn primary" data-sens="' + esc(run.id) + '">' + esc(o.button) + '</button> <span class="small soft">or leave it: the table above stands on its own.</span></p>' +
        '<details class="more"><summary>How it is computed</summary><p class="small">' + esc(o.text) + '</p></details></section>';
    }
    return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
      '<p class="takeaway-line">Not computed yet: it is its own step, because it takes minutes.</p><p>' + esc(o.text) + '</p>' +
      '<p><button type="button" class="btn primary" data-sens="' + esc(run.id) + '">' + esc(o.button) + '</button> <span class="small soft">or leave it: the table above stands on its own.</span></p></section>';
  }
  function arrowSvg(a) {
    if (a === 'none') { return '<span class="arrow none" data-arrow="none" aria-hidden="true">–</span>'; }
    return '<svg class="arrow ' + a + '" data-arrow="' + a + '" viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">' +
      (a === 'up' ? '<path d="M7 1.5 12.5 9H9v3.5H5V9H1.5z"/>' : '<path d="M7 12.5 1.5 5H5V1.5h4V5h3.5z"/>') + '</svg>';
  }
  function moveBar(x) {
    if (!isNum(x.change) || x.change === 0) { return ''; }
    var mid = 60, ln = (mid - 3) * x.share, a = x.change > 0 ? mid : mid - ln;
    return '<svg class="mvbar" viewBox="0 0 120 12" aria-hidden="true"><rect class="' + (x.change > 0 ? 'more' : 'less') + '" x="' + a.toFixed(1) + '" y="1" width="' + ln.toFixed(1) + '" height="10"/><path class="lim" d="M60 0V12"/></svg>';
  }
  var ENDS = {shown: false};
  function endsRef() {
    return '<p class="small soft endsref">' + 'Two ends of friction, each an assumption of the tool: see <a href="#friction-ends" data-jump="friction-ends">the box above</a>.</p>';
  }
  // issue 88, family 7: the fold of a statement or of a card's head
  function sensFold(key, title, about, lines) {
    if (!lines || !lines.length) { return ''; }
    key = 'sens_' + key;
    return '<details class="rdet sfold" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>' + esc(title) + '<span class="sr">: ' + esc(about) + '</span></summary>' +
      lines.map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</details>';
  }
  function sensTags(ts) { return (ts || []).map(function (t) { return ' <span class="tag' + (t.indexOf('changes the ') === 0 ? ' chg' : '') + '">' + esc(t) + '</span>'; }).join(''); }
  function outsideItem(a) {
    if (!a.short) { return '<li>' + chip(a.kind, a.status_words) + ' <b>' + esc(a.name) + '</b>: ' + esc(a.how) + '</li>'; }
    return '<li>' + chip(a.kind, a.status_words) + ' <b>' + esc(a.name) + '</b>' + a.short.map(function (s) {
      return '<p class="sline"><span class="sfirst">' + esc(s.line) + '</span>' + sensTags(s.tags) + '</p>' + (s.first ? '<p class="cond">' + esc(s.first) + '</p>' : '');
    }).join('') + sensFold('out_' + a.name, 'details', a.name, a.fold) + '</li>';
  }
  function moveWords(m, x) {
    var s = x.short;
    if (!s) {
      return 'Raising <b>' + esc(x.setting) + '</b> by ' + esc(x.step) + (x.end_words ? ' (' + esc(x.end_words) + ')' : '') + ': <b class="dir-' + x.arrow + '">' + esc(x.words) + '</b>' + (x.amount ? ', ' + esc(x.amount) : '') +
        '<span class="cond">' + esc(x.note) + '</span>';
    }
    return '<span class="sfirst">Raising <b>' + esc(s.setting) + '</b> by ' + esc(s.step) + ': ' + esc(s.margin_name) + ', ' + (s.amount ? esc(s.amount) + ' ' : '') + '<b class="dir-' + x.arrow + '">' + esc(s.effect) + '</b>' + (s.side ? ', ' + esc(s.side) : '') + '.</span>' + sensTags(s.tags) +
      sensFold('mv_' + m.pass_id + '_' + m.id + '_' + x.id, 'details', s.line, x.fold);
  }
  function apartHtml(m) {
    if (!m.apart.length) { return ''; }
    return '<details class="apart"><summary>Settings that do not move it here</summary>' + (m.apart_lists ? m.apart_lists.map(function (g) {
      return '<p class="cond">' + esc(g.title) + '</p><ul class="small">' + g.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
    }).join('') : '<p class="cond">' + esc(m.apart.join('; ')) + '.</p>') + '</details>';
  }
  function frictionBox(st) {
    if (!st.friction_ends) { return ''; }
    if (ENDS.shown) { return endsRef(); }
    ENDS.shown = true;
    // issue 88, family 7: one line at the head of the card, all that is known of the ends in its fold
    if (st.friction_ends_short) {
      return '<div class="ends" id="friction-ends"><p><strong>' + esc(st.friction_ends_heading) + '</strong> ' + esc(st.friction_ends_short) + '</p>' +
        sensFold('ends', 'What is known of friction against speed', 'the friction ends', st.friction_ends_lines) + '</div>';
    }
    return '<div class="ends" id="friction-ends"><p><strong>' + esc(st.friction_ends_heading || 'Two ends, each an assumption of the tool.') + '</strong> ' + esc(st.friction_ends) + '</p></div>';
  }
  function movesCard(sv) {
    var h = '<section class="card setup-card" id="setup-moves"><h2>What moves the closest limits</h2>' + (sv.moves_caveat ? '<p class="small soft">' + esc(sv.moves_caveat) + '</p>' : '<p class="small soft">' + esc(sv.intro) + '</p>');
    sv.statements.forEach(function (st) {
      if (st.already_outside.length) {
        h += '<h3>On ' + esc(st.pass_name) + ', already outside at the operating point</h3><ul class="outlist">' + st.already_outside.map(outsideItem).join('') + '</ul>';
      }
      h += frictionBox(st);
    });
    h += howTo(sv.moves_how_to_read, sv.moves_how_to_read_points, 'moves', 'What moves the closest limits');
    // SPEC28 package 9 (T6): sort by the effect, keep one setting (06f_tables.js)
    var ms = movesState(sv), hidden = 0;
    TBL.moves = {draw: function () { ENDS.shown = true; return movesBlock(sv); }, act: function (a, val) {
      if (a === 'msort') { ms.st.sort = ms.st.sort === val ? null : val; } else if (a === 'setting') { ms.st.filter.setting = ms.st.filter.setting === val ? null : val; } else { return false; }
      tableRedraw('moves', '[data-tc="moves"][data-act="' + a + '"][data-v="' + val + '"]'); return true; },
      say: function () { var s2 = movesState(sv); return s2.pick ? 'Showing only ' + s2.names[s2.pick] + '.' : 'Every setting shown.'; }};
    h += '<div class="tblock" data-table="moves">' + movesTools(sv, ms);
    sv.moves.forEach(function (g) {
      var items = g.items.filter(function (m) { return !ms.pick || movesBy(m, ms).length; });
      hidden += g.items.length - items.length;
      if (!items.length) { return; }
      h += '<h3 class="grp">' + esc(g.title) + '</h3>';
      items.forEach(function (m) {
        h += '<div class="mv"><p class="mvh">' + chip(m.kind, m.status_words) + ' <b>' + esc(m.name) + '</b> on ' + esc(m.short) + (m.margin ? '<span class="cond">' + esc(m.margin) + '</span>' : '') + '</p><ul class="mvl">' +
          movesBy(m, ms).map(function (x) {
            return '<li><span class="mvg">' + arrowSvg(x.arrow) + moveBar(x) + '</span><div class="mvw">' + moveWords(m, x) + '</div></li>';
          }).join('') + (m.moved_by.length ? '' : '<li>No setting of the list moves it.</li>') + '</ul>' +
          apartHtml(m) + '</div>';
      });
    });
    if (hidden) { h += '<p class="small soft">' + hidden + ' margin' + (hidden > 1 ? 's are' : ' is') + ' not moved by ' + esc(ms.names[ms.pick]) + '.</p>'; }
    return h + '</div>' + (sv.moves_caveat ? sensFold('how', 'How this was computed', 'What moves the closest limits', [sv.intro]) : '') + '</section>';
  }
  // the block of the moves card that its controls redraw
  function movesBlock(sv) {
    var html = movesCard(sv), i = html.indexOf('<div class="tblock" data-table="moves">');
    var end = html.lastIndexOf('<details class="rdet sfold" data-more="sens_how"');
    return html.slice(i, end > i ? end : html.length - '</section>'.length);
  }
  var WB = {w: 240, h: 26, x0: 8, x1: 232};
  function windowBar(row) {
    var b = row.bar;
    if (!b) { return ''; }
    var pts = [b.low, b.high, b.value];
    row.directions.forEach(function (d) { if (d.segment) { var sg = d.dir === 'up' ? 1 : -1; pts.push(b.value + sg * d.segment.near, b.value + sg * d.segment.far); } });
    var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts);
    if (!(hi > lo)) { return ''; }
    function X(t) { return WB.x0 + (WB.x1 - WB.x0) * (t - lo) / (hi - lo); }
    // package 5 (B4): the bar takes the block's full width (stretched across; its lines keep
    // their width)
    var s = '<svg class="wbar2" viewBox="0 0 ' + WB.w + ' ' + WB.h + '" preserveAspectRatio="none" role="img" aria-label="' + esc('range searched ' + b.low_words + ' to ' + b.high_words + ', now ' + b.value_words) + '">' +
      '<rect class="track" x="' + X(b.low).toFixed(1) + '" y="11" width="' + (X(b.high) - X(b.low)).toFixed(1) + '" height="4"/>';
    row.directions.forEach(function (d) {
      var g = d.segment; if (!g) { return; }
      var sg = d.dir === 'up' ? 1 : -1, a = X(b.value), e = X(b.value + sg * g.near);
      s += '<rect class="seg ' + g.kind + '" data-dir="' + d.dir + '" data-kind="' + g.kind + '" x="' + Math.min(a, e).toFixed(1) + '" y="8" width="' + Math.abs(e - a).toFixed(1) + '" height="10"/>';
      if (g.kind === 'bracket' && g.far > g.near) { var e2 = X(b.value + sg * g.far); s += '<rect class="seg bracket2" data-dir="' + d.dir + '" data-kind="bracket_unknown" x="' + Math.min(e, e2).toFixed(1) + '" y="8" width="' + Math.abs(e2 - e).toFixed(1) + '" height="10"/>'; }
      if (g.kind === 'end') { s += '<path class="stop" vector-effect="non-scaling-stroke" d="M' + e.toFixed(1) + ' 3V23"/>'; }
    });
    return s + '<path class="now" vector-effect="non-scaling-stroke" d="M' + X(b.value).toFixed(1) + ' 2V24"/></svg><span class="wscale small soft"><span>' + esc(b.low_words) + '</span><span>' + esc(b.high_words) + '</span></span>';
  }
  function windowRow(row, two) {
    var dirs = row.directions.slice().sort(function (a, b) { return a.dir === 'down' ? -1 : 1; });
    return '<div class="wrow">' + (two ? '<p class="endname">' + esc(row.end_words) + '</p>' + (row.end_note ? '<p class="small soft">' + esc(row.end_note) + '</p>' : '') : '') + '<div class="wfig">' + windowBar(row) + '</div><ul class="wdirs">' +
      dirs.map(function (d) {
        return '<li><span class="dir">' + (d.dir === 'up' ? '↑ up' : '↓ down') + '</span> ' + wchip(d.mark, d.status_words) + ' <span>' + esc(d.amount) + '</span>' +
          (d.ends_it && d.status !== 'NO_LINK_IN_MODEL' && d.status !== 'NO_MARGIN_USED_UP_IN_RANGE' ? '<span class="cond">ended by: ' + esc(d.ends_it) + '</span>' : '') +
          (d.only_no_effect ? '<span class="cond">the change is below what the model resolves</span>' : '') + '</li>';
      }).join('') + '</ul></div>';
  }
  function windowsCard(sv) {
    var short = !!sv.windows_caveat;       // issue 88, family 7: the caveats once, here
    var h = '<section class="card setup-card" id="setup-windows"><h2>How far each setting can go</h2>' + (short ? '<p class="small soft endsref">' + esc(sv.windows_caveat) + (ENDS.shown && sv.windows.some(function (p) { return p.settings.some(function (s) { return s.two_ends; }); }) ?
      ' ' + esc(sv.windows_ends) + ' <a href="#friction-ends" data-jump="friction-ends">the friction ends above</a>.' : '') + '</p>' : '') + howTo(sv.windows_how_to_read, sv.windows_how_to_read_points, 'windows', 'How far each setting can go');
    sv.windows.forEach(function (p) {
      if (p.already_outside.length) {
        h += '<p class="wout">' + wchip('w-out', 'others already outside') + ' On ' + esc(p.pass_name) + ', already outside at the operating point: ' + esc(p.already_outside.join('; ')) + (short ? '. The windows leave them out.</p>' : '. Every window below is among the other margins, ended only by a margin against an entered or published limit.</p>');
      }
      var st = sv.statements.filter(function (x) { return x.label === p.label; })[0];
      if (st && p.settings.some(function (s) { return s.two_ends; }) && !(short && ENDS.shown)) { h += frictionBox(st); }
      // SPEC28 package 9 (T5): sort by room, "ends inside the range", one friction end
      var w = windowsState(p);
      TBL.windows = {draw: function () { return windowsBlock(sv, p); }, say: function () { var w2 = windowsState(p); return w2.list.length + ' of ' + p.settings.length + ' settings shown.'; }};
      h += windowsBlock(sv, p, w);
    });
    h += '<details class="more"><summary>What the window marks mean</summary><ul class="small wlg">' + sv.window_legend.map(function (l) { return '<li>' + wchip(l.mark, l.words) + ' ' + esc(l.meaning) + '.</li>'; }).join('') + (short ? '<li>Every window is among the other margins, ended only by a margin against an entered or published limit.</li>' : '') + '</ul></details>';
    if (sv.speed_terms.length || sv.limitations.length) {
      h += '<details class="more"><summary>The speed term of the gauge budget, and the limits of this step</summary><ul class="small">' + sv.speed_terms.concat(sv.limitations).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
    }
    return h + '</section>';
  }
  function windowsBlock(sv, p, w) {
    w = w || windowsState(p);
    var h = '<div class="tblock" data-table="windows">' + windowsTools(sv, p, w);
    h += '<div class="wsets">' + w.list.map(function (s) {
        if (s.not_available) { return '<div class="wset na"><p class="wsh"><b>' + esc(s.words.charAt(0).toUpperCase() + s.words.slice(1)) + '</b></p><p class="small soft">Not moved: ' + esc(s.not_available) + '.</p></div>'; }
        var rows = w.end && s.two_ends ? s.rows.filter(function (r) { return r.end === w.end; }) : s.rows;
        return '<div class="wset"><p class="wsh"><b>' + esc(s.words.charAt(0).toUpperCase() + s.words.slice(1)) + '</b>' + (s.qualifier ? ' <span class="soft small">(' + esc(s.qualifier) + ')</span>' : '') + (s.now ? ' <span class="now">now ' + esc(s.now) + '</span>' : '') + (s.tag ? sensTags([s.tag]) : '') + '</p>' +
          (s.two_ends && rows.length > 1 && !sv.windows_caveat ? '<p class="small soft">' + esc(s.ends_note || 'Two ends, one row each: the tool\'s two assumptions on friction (see the box above). Read them together.') + '</p>' : '') +
          rows.map(function (r) { return windowRow(r, s.two_ends); }).join('') + '<p class="small soft">Range searched: ' + esc(s.range_from) + '.</p></div>';
      }).join('') + '</div>';
    h += '<details class="more"><summary>The full sentence for each setting (' + p.sentences.length + ')</summary><ul class="small">' + (p.sentence_lines || p.sentences.map(function (t) { return [t]; })).map(function (ls) { return '<li>' + ls.map(function (t, i) { return i ? '<p>' + esc(t) + '</p>' : esc(t); }).join('') + '</li>'; }).join('') + '</ul></details>';
    return h + '</div>';
  }

  function renderSetupResult(st) {
    var sum = st.summary, run = st.run, v = sum.setup_view;
    ecDisposeAll();                       // SPEC28 package 10: no instance outlives its drawing
    S.summary = sum;
    S.resultGeometry = null;
    setTopbar('setup');
    resetGloss();
    ENDS.shown = false;
    var sv0 = sum.setup_sensitivity_view, av = sum.along_coil_view;
    var bar = [['setup-table', 'Table']];
    if (v.available && sv0 && sv0.available) { bar.push(['setup-moves', 'What moves it']); }
    else if (v.available && run.kind !== 'sensitivity' && sum.sensitivity_offer) { bar.push(['setup-offer', 'What moves it']); }
    if (v.available && av && av.available) { bar.push(['along-coil', 'Along the coil']); }
    var rv = sum.setup_recipe_view;
    if (v.available && rv && rv.available) { bar.splice(0, 0, ['recipe-passes', 'Proposed passes']); }
    // issue 88: chips to the computed blocks after the limits (06k_breaks.js, 06l_output.js)
    if (v.available && v.break_indicators) { bar.push(['break-indicators', 'Strip break indicators']); }
    if (v.available && v.output_energy) { bar.push(['output-energy', 'Output and drive energy']); }
    bar.push(['trust', 'Trust']);
    var h = '<div class="wrap setup-result result">' + (v.available ? resultBar(bar, run) : '');
    // SPEC28 5.2: the result is drawn part by part; a part that fails is a small card in its
    // place ("This part could not be drawn: …") and the rest is drawn as it is
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum);
    if (!v.available && v.part_failed) {        // issue 100: the table alone could not be drawn
      part('Along the coil', function () { h = h + alongCard(sum); });
    } else if (!v.available) {
      h += '<section class="card errorbox"><h2>The set-up check could not be shown</h2><p>' + esc(v.reason) + '</p></section>';
    } else {
      h += m3dPairOpen(sum);              // issue 97: the frame and the card only with the 3D view on
      part('Set-up check', function () { h += setupTop(sum, run); });
      part('On the mill', function () { h += m3dsCard(sum); });
      // SPEC27 package 7: the proposed passes above the per-pass tables (one part: drawn together)
      part(rv && rv.available ? 'The proposed passes, and how close each limit is' : 'How close each limit is', function () { h += recipeCard(sum) + passCard(v); });
      h += m3dPairClose(sum);
      // SPEC29 package 18: the doubled last pass, an estimate, under the per-pass tables
      if (v.doubled_part) { part(v.doubled_part.title, function () { h += doubledCard(v); }); }
      // SPEC30 package 11: the waits between the passes, only when they are entered (06j_waits.js)
      if (sum.between_passes_view && sum.between_passes_view.available) { part(sum.between_passes_view.title, function () { h += betweenCard(sum); }); }
      var sv = sum.setup_sensitivity_view;
      if (sv && sv.available) {
        part('What moves the closest limits', function () { h += movesCard(sv); });
        part('How far each setting can go', function () { h += windowsCard(sv); });
      }
      else if (run.kind === 'sensitivity' && sv && !sv.available) { h += '<section class="card"><h2>What moves it</h2><p>' + esc(sv.reason) + '</p></section>'; }
      else { part('What moves it, and how far each setting can go', function () { h += offerCard(sum, run); }); }
      part('Along the coil', function () {
        h += alongCard(sum);                    // SPEC25 package 9: after the existing cards
      });
    }
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool noticed about this case, and what it never does.</p>' +
        notesHtml(sum) + sprayBandsHtml(sum.spray_bands) + '<h3>Always true</h3><ul class="small">' + sum.limitations.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway">' +
        (run.report_available !== false ? '<button type="button" class="btn" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button>' +
        (run.base_run_id && !run.base_deleted ? '<button type="button" class="btn" data-open-run="' + esc(run.base_run_id) + '">Back to the table without it</button>' : '') +
        '<button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div>' +
        (run.base_run_id && run.base_deleted ? '<p class="small soft">Made from a run that was deleted since.</p>' : '') + '<div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
    chartStops();
    if (fitDrawings()) { renderSetupResult(st); return; }
    ecMount(app);
  }
  // ------------------------------------------------------------------ along the coil (SPEC25 package 9)
  // Inputs: three folds of "Your mill" on the set-up path only (outside the add-on group list).
  // Result: the card "Along the coil". Words, kinds and every number come from band_plain
  // (along_coil_view); each chart point is a value of a result row (L17), nothing is computed.
  SC_MARK.computed = '<path d="M6 1.3 10.7 6 6 10.7 1.3 6z" class="o"/>';
  function foldLineHtml(id) {
    var st = (model().setup || {})[id] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  ['coil_run', 'between_passes', 'reel_drives', 'speed_law'].forEach(function (id) { VIEWS['fold_' + id] = function () { return foldLineHtml(id); }; });
  // SPEC30 package 11: the waits between the passes, one row per route pass after the first
  // (band_plain's bp_route, from the built case); a row keeps its wait while its pass stays in
  // the route. The answer is null while no row has a wait.
  function waitRows() {
    var route = (model().setup || {}).bp_route || [], cur = Array.isArray(val('bp_waits')) ? val('bp_waits') : [];
    return route.map(function (r) {
      var old = cur.filter(function (x) { return x && x.pass === r.label; })[0];
      return {pass: r.label, wait_before_s: old && isNum(old.wait_before_s) ? old.wait_before_s : null};
    });
  }
  VIEWS.bpwaits = function () {
    var q = Q.bp_waits, route = (model().setup || {}).bp_route || [];
    if (!q) { return ''; }
    if (!route.length) { return '<p class="small soft">The route has one pass: there is no wait to enter.</p>'; }
    var f = q.fields[1], rows = waitRows();
    return '<div class="scrollbox"><table class="listedit waitsedit"><thead><tr><th scope="col">' + esc(q.fields[0].label) + '</th><th scope="col">' + esc(f.label) + ' (' + esc(f.unit_label) + ')</th></tr></thead><tbody>' +
      rows.map(function (r, i) {
        var name = route[i].name;
        return '<tr><td class="lname wpass">' + esc(name) + '</td><td class="lf" data-label="' + esc(f.label + ' (' + f.unit_label + ')') + '"><input type="number" step="any" min="0" id="f-wait-' + i + '" data-wait="' + esc(r.pass) + '" aria-label="' + esc(f.label + ', ' + name) + '" value="' + (isNum(r.wait_before_s) ? esc(r.wait_before_s) : '') + '" placeholder="none"></td></tr>';
      }).join('') + '</tbody></table></div>';
  };
  // the coil weight's packing share, made by the check reply; shown only beside the weight it was
  // made for, and not while the field shows a refusal
  VIEWS.packshare = function () {
    var ps = (model().setup || {}).packing_share;
    return ps && ps.answer === val('ac_coil_mass') && !shownErr('ac_coil_mass') ? '<p class="small packshare">' + esc(ps.words) + '</p>' : '';
  };
  function passesChoice(q) {
    // a case file may name its passes as a list: shown as one more choice, kept as it is
    var v = val(q.id);
    if (!Array.isArray(v)) { return null; }
    var name = 'f-' + q.id;
    return '<fieldset class="chips"><legend class="sr">' + esc(qWord(q)) + '</legend>' + q.choices.map(function (c, i) {
      return '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-' + i + '" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(c.value)) + '">' + esc(c.label) + '</label>';
    }).join('') + '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-l" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(v)) + '" checked>The passes the case file names: ' + esc(v.join(', ')) + '</label></fieldset>';
  }
  function setupMillFolds() {
    return (M.setup_mill_folds || []).map(function (g) {
      var open = S.openMore && S.openMore['fold_' + g.id];
      var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && visible(q); });
      var sub = {};
      (g.subheadings || []).forEach(function (sh) {
        var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
        if (first) { sub[first.id] = sh.title; }
      });
      return '<details class="addons setup-targets setup-fold" data-more="fold_' + g.id + '" id="fold-' + g.id + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
        '</span> <span data-view="fold_' + g.id + '">' + foldLineHtml(g.id) + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
        qsHtml(qs, sub) + '</details>';
    }).join('');
  }
  // the run bar's line: one short sentence for the kind of run chosen (the side panel keeps the
  // whole sentence with its caveat)
  function alongReadyLine() { var t = ((model().setup || {}).along_coil_ready_short || {})[S.profile] || ''; return t ? ' ' + t : ''; }

  // ------------------------------------------------------------------ the card's charts
  function cap(t) { return t ? t.charAt(0).toUpperCase() + t.slice(1) : ''; }

  // ------------------------------------------------------------------ the card
  function acTable(t) {
    if (!t || !t.rows.length) { return ''; }
    return '<div class="actabw"><table class="actab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      t.rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td data-label="' + esc(t.head[i]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>';
  }
  function needsHtml(needs) {
    if (!needs || !needs.length) { return ''; }
    return '<ul class="acneeds">' + needs.map(function (n) {
      return '<li>Needs: “' + esc(n.wording) + '” <button type="button" class="btn link" data-goto="' + esc(n.question) + '">Go to this question</button></li>';
    }).join('') + '</ul>';
  }
  function acBlock(b) {
    return '<div class="acblk">' + (b.title ? '<p class="acbt">' + esc(b.title) + '</p>' : '') + needsHtml(b.needs) +
      (b.sentences && b.sentences.length ? '<ul class="small">' + b.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      (b.table && b.table.rows.length ? '<details class="actd"><summary>The table, row by row (' + b.table.rows.length + ' rows)</summary>' + acTableBlock(b.table) + '</details>' : '') + '</div>';   // SPEC28 package 9 (T4)
  }
  function acLineHtml(l, pass) {
    var open = S.acOpen && S.acOpen[pass + ':' + l.id];
    // interface review package 2 (C1): the closed row says one fact; the whole sentence opens
    // with the row
    return '<li class="acrow r-' + l.kind + '" data-line="' + esc(l.id) + '"><details class="acdet" data-acline="' + esc(pass + ':' + l.id) + '"' + (open ? ' open' : '') + '><summary><span class="acs1">' + chip(l.kind, l.words) + '<b>' + esc(l.title) + '</b></span>' +
      '<span class="act' + (l.fact ? ' fact' : '') + '">' + esc(l.fact || l.text) + '</span></summary><div class="acbody">' + (l.fact ? (l.text_lines || [l.text]).map(function (t) { return '<p class="aclong">' + esc(t) + '</p>'; }).join('') : '') + needsHtml(l.needs) +
      (l.sentences.length ? '<ul class="small">' + l.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      l.blocks.map(acBlock).join('') + '</div></details></li>';
  }
  function endsLines(v) { return (v.ends_lines && v.ends_lines.length ? v.ends_lines : [v.ends_note]).map(function (t) { return '<p class="small">' + esc(t) + '</p>'; }).join(''); }
  function alongCard(sum) {
    var v = sum.along_coil_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card along" id="along-coil"><h2>Along the coil</h2><p class="stmt">' + esc(v.statement) + '</p>';
    if (v.failed) { return h + '<p class="banner">' + esc(v.reason) + '</p>' + oosHtml(v) + '</section>'; }
    h += recipeStatesFold(sum);              // SPEC27 package 7: the card's first fold
    h += '<p class="small soft">' + esc(v.ramp_sentence) + '</p>';
    var many = v.passes.length > 1;
    v.passes.forEach(function (p) {
      if (many) { h += '<h3 class="pname">' + esc(p.pass_name) + '</h3>'; } else { h += '<p class="small lab2">' + esc(p.pass_name) + '</p>'; }
      h += '<ul class="acl">' + p.lines.map(function (l) { return acLineHtml(l, p.label); }).join('') + '</ul>';
    });
    h += offGaugeHtml(v);                    // issue 95: the strip outside the tolerance (06l_output.js)
    h += '<p class="legend2">' + v.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p>';
    if (v.ends_note && ENDS.shown) {
      // the box is on the page already (finding 7): one line here, this card's own note folded
      h += endsRef() + '<details class="more"><summary>Friction against speed, on this card</summary>' + endsLines(v) + (v.entered_law ? '<p class="small">' + esc(v.entered_law) + '</p>' : '') + '</details>';
    } else if (v.ends_note) {
      ENDS.shown = true;
      h += '<div class="ends" id="friction-ends"><p><strong>' + esc(v.ends_heading || '') + '</strong> ' + esc(v.ends_short || v.ends_note) + '</p>' + (v.ends_short ? '<details class="rdet"><summary>What is known of friction against speed</summary>' + endsLines(v) + '</details>' : '') + (v.entered_law ? '<p>' + esc(v.entered_law) + '</p>' : '') + '</div>';
    }
    // SPEC28 package 10: the charts are drawn by the ECharts adapter (06g_echarts.js) from their
    // descriptions; the time charts of one pass share a read-out (group); a chart not formed keeps
    // its sentence. Summaries stored before package 8 carry no description: today's drawing.
    v.passes.forEach(function (p, pi) {
      var c = p.charts, pre = many ? p.short + ': ' : '', grp = 'along-' + pi;
      var described = function (e) { return !!(e && e.chart_id && e.series); };
      if (c.timeline) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.timeline) + '</h3>' + howTo(v.how_to_read.timeline, (v.how_to_read_points || {}).timeline, 'timeline' + pi, pre + v.chart_titles.timeline) +
          (described(c.timeline) ? ecAlong(c.timeline, 'timeline', grp) : ecNoChart());
      }
      if (c.crown.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.crown) + '</h3>' + howTo(v.how_to_read.crown, (v.how_to_read_points || {}).crown, 'crown' + pi, pre + v.chart_titles.crown) + c.crown.map(function (e) {
          if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not formed, not drawn: ' + esc(e.reason) + '.</p>'; }
          if (!described(e)) { return ecNoChart(); }
          return '<div class="acfig" data-chart="crown" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'crown', grp) +
            (e.range_stated.length ? '<p class="small soft">' + esc(e.range_stated.join(' ')) + '</p>' : '') + '</div>';
        }).join('');
      }
      if (c.tail.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.tail) + '</h3>' + howTo(v.how_to_read.tail, (v.how_to_read_points || {}).tail, 'tail' + pi, pre + v.chart_titles.tail) + c.tail.map(function (e) {
          if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not drawn, ' + esc(e.reason) + '.</p>'; }
          if (!described(e)) { return ecNoChart(); }
          return '<div class="acfig" data-chart="tail" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'tail', null) + '</div>';
        }).join('');
      }
    });
    h += '<details class="more"><summary>The values the coil run used, and the limits of this part</summary><ul class="small">' + v.inputs.concat(v.film ? [v.film] : []).concat(v.limitations).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
    return h + oosHtml(v) + '</section>';
  }
  function oosHtml(v) {
    return '<div class="oos" id="along-oos"><p class="lab2">Not covered along the coil:</p><ul class="small">' + v.out_of_scope.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
  }
  // ------------------------------------------------------------------ the recipe (SPEC27 package 7)
  // Inputs: on the set-up path, "Where the passes come from" (use my passes / propose passes for
  // me) above the route, with the stock and product gauges, the transfer gauges and the fold "How
  // the tool chooses"; in "Your mill", the fold "Your recipe values". Result: the card "The
  // proposed passes" and the fold "The recipe, state by state" of "Along the coil". Words, kinds
  // and every number come from band_plain (recipe_view, recipe_states_view); each chart point is a
  // value of a result row (L17), nothing is computed here.
  SC_MARK.no_model = '<circle cx="6" cy="6" r="4.6" class="o d"/><path d="M3.4 8.6 8.6 3.4" class="k2"/>';
  function isPropose() { return isSetup() && val('recipe_mode') === 'propose'; }
  function recipeFold(id) { return (M.recipe_folds || []).filter(function (g) { return g.id === id; })[0]; }
  function recipeFoldLine(id) {
    var st = (model().setup || {})[id] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  ['recipe_choose', 'recipe_values'].forEach(function (id) { VIEWS['fold_' + id] = function () { return recipeFoldLine(id); }; });
  function recipeFoldHtml(id) {
    var g = recipeFold(id);
    if (!g) { return ''; }
    var open = S.openMore && S.openMore['fold_' + g.id];
    var qs = g.questions.map(function (k) { return Q[k]; }).filter(function (q) { return q && visible(q); });
    if (!qs.length) { return ''; }
    var sub = {};
    (g.subheadings || []).forEach(function (sh) {
      var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
      if (first) { sub[first.id] = sh.title; }
    });
    return '<details class="addons setup-targets setup-fold" data-more="fold_' + g.id + '" id="fold-' + g.id + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
      '</span> <span data-view="fold_' + g.id + '">' + recipeFoldLine(g.id) + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
      qsHtml(qs, sub) + '</details>';
  }
  // the product gauge: "from the product" while the value is the one filled in from the catalogue
  VIEWS.recipegauge = function () {
    var g = (model().setup || {}).recipe_gauge;
    var fl = (model().setup || {}).recipe_floor;    // SPEC29 package 18: a gauge covered with a mark
    // shown only beside the gauge it was made for, and not while the field shows a refusal
    var here = fl && fl.answer === val('recipe_product_gauge') && !shownErr('recipe_product_gauge');
    var mark = here && fl.mark ? '<p class="small floormark"><span class="badge est">covered with a mark</span> ' + esc(fl.mark) + '</p>' :
      here && fl.note ? '<p class="small soft floormark">' + esc(fl.note) + '</p>' : '';
    if (S.answers.origins.recipe_product_gauge === 'product' && isNum(val('recipe_product_gauge'))) {
      return '<p class="small"><span class="badge fromprod">from the product</span> Type your order\'s gauge to replace it.</p>' + mark;
    }
    return mark + (g && g.gauge_m === null && g.words && !isNum(val('recipe_product_gauge')) ? '<p class="small soft">' + esc(g.words) + '</p>' : '');
  };
  // the choice above the route: "Use my passes" is today's way (a "Don't know" there is it too)
  function recipeChoiceHtml() {
    var q = Q.recipe_mode;
    if (!q) { return ''; }
    var h = '<div class="q recipe-choice" id="f-q-recipe_mode" data-q="recipe_mode"><p class="w" id="f-l-recipe_mode">' + esc(qWord(q)) + '</p>' +
      helpHtml(q, 'f', qHelp(q), qMore(q)) + chipGroup(q, FORM, q.choices, val('recipe_mode') || 'mine', null) +
      '<div class="err" role="alert">' + esc(shownErr('recipe_mode')) + '</div></div>';
    if (!isPropose()) { return h; }
    h += '<div class="recipe-in">';
    ['recipe_stock', 'recipe_product_gauge', 'recipe_transfer'].forEach(function (id) {
      if (!Q[id] || !visible(Q[id])) { return; }
      h += renderQ(Q[id]);
      if (id === 'recipe_product_gauge') { h += '<div data-view="recipegauge">' + VIEWS.recipegauge() + '</div>'; }
    });
    return h + recipeFoldHtml('recipe_choose') + '</div>';
  }
  function recipeReadyLine() { var t = ((model().setup || {}).recipe_ready_short || {})[S.profile] || ''; return t ? ' ' + t : ''; }

  // ------------------------------------------------------------------ the card "The proposed passes"
  function rcLog(v) { return Math.log(v) / Math.LN10; }
  function rcTicks(lo, hi) {
    var out = [];
    for (var e = Math.floor(rcLog(lo)) - 1; e <= Math.ceil(rcLog(hi)); e++) {
      [1, 2, 5].forEach(function (k) { var t = k * Math.pow(10, e); if (t >= lo * 0.999 && t <= hi * 1.001) { out.push(t); } });
    }
    return out;
  }
  function rcList(items) { return items && items.length ? '<ul class="small">' + items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : ''; }
  function rcFold(title, inner, id) {
    if (!inner) { return ''; }
    var open = S.openMore && S.openMore[id];
    return '<details class="more rcdet" data-more="' + id + '"' + (open ? ' open' : '') + '><summary>' + esc(title) + '</summary>' + inner + '</details>';
  }
  function recipeCard(sum) {
    var v = sum.setup_recipe_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card recipe" id="recipe-passes"><h2>' + esc(v.title) + '</h2>';
    if (!v.proposed) {
      return h + '<p>' + esc(v.sentence) + '</p>' + needsHtml(v.needs) + rcList(v.sentences) + '</section>';
    }
    h += '<p class="stmt">' + esc(v.statement) + '</p>';
    if (v.doubled) { h += '<p class="banner">' + esc(v.doubled) + '</p>'; }
    h += '<p class="rcsent">' + esc(v.sentence) + '</p>';
    // SPEC28 package 10: the ECharts adapter draws it from its description (today's drawing for
    // a summary stored before package 8)
    var binds = '<ol class="rcbinds small">' + (v.chart.proposal || []).filter(function (q) { return q.pass > 0; }).map(function (q) { return '<li><b>' + esc(q.name || '') + '</b>: ' + esc(q.label || '') + '</li>'; }).join('') + '</ol>';
    h += howTo(v.how_to_read) + (v.chart.chart_id && v.chart.series ? ecRecipe(v.chart, binds) : ecNoChart());
    h += rcList(v.more);
    h += recipeDoubledHtml(v.doubled_row);            // SPEC29 package 18 (06h_thin.js)
    h += rcFold('Why the doubled last pass is not proposed', rcList(v.doubled_lines), 'rc_doubled');
    var d = v.details || {};
    h += rcFold('The fewest passes under each set of limits', rcList(v.more_fold) + acTable(d.tiers), 'rc_tiers');
    h += rcFold('What binds, pass by pass', rcList(v.bound_lines) + (d.binds ? bindsBlock(d.binds) : ''), 'rc_binds');     // SPEC28 package 9 (T7)
    h += rcFold('The speed window of each pass, one row per friction end', acTable(d.windows), 'rc_windows');
    h += rcFold('Friction levels', d.friction ? '<p class="small">' + esc(d.friction) + '</p>' : '', 'rc_friction');
    h += rcFold('Your passes beside the proposal', rcList(v.comparison), 'rc_cmp');
    h += rcFold('How the proposal was checked', rcList(v.check), 'rc_check');
    h += rcFold('Pinholes at the product gauge', pinholesHtml(v.pinholes), 'rc_pinholes');
    return h + '</section>';
  }

  // ------------------------------------------------------------------ "The recipe, state by state"
  function rcCellTip(c) {
    return [c.tip].concat((c.plant || []).map(function (q) { return q.tip; })).filter(Boolean).join(' ');
  }
  function rcPlant(c) {
    return (c.plant || []).map(function (q) { return '<span class="rcpl">' + chip(q.kind, q.text) + '<span class="sr"> (' + esc(q.words) + ')</span></span>'; }).join('');
  }
  // a matrix cell: the first value (the other friction ends and points behind the tooltip); with
  // the friction-end switch (SPEC28 package 9, T3) the line of that end in place of "+N"
  function rcMatCell(c, col, sw) {
    var pin = sw && sw.pin === col ? ' rc-pin' : '';
    if (!c || c.kind === 'blank') { return '<td class="rc-blank' + pin + '" data-col="' + col + '"></td>'; }
    if (c.kind === 'na') { return '<td class="rc-na' + pin + '" data-col="' + col + '"><span class="sr">not applicable</span><span aria-hidden="true">·</span></td>'; }
    var tip = rcCellTip(c), pick = sw ? rcLinesFor(c, sw.end, sw.shorts) : null;
    var ls = pick || [c.lines[0] || {end: '', text: ''}], more = pick ? 0 : c.lines.length - 1;
    return '<td class="rc-' + esc(c.kind) + pin + '" data-col="' + col + '">' + (tip ? '<span class="mark rcv" tabindex="0" data-tip="' + esc(tip) + '">' : '<span class="rcv">') +
      (ls.length ? ls.map(function (first) { return (first.end ? '<span class="rcend">' + esc(first.end) + ':</span> ' : '') + esc(first.text); }).join('; ') : '<span class="soft">no line for this end</span>') + (more > 0 ? ' <span class="rcmore">+' + more + '</span>' : '') + '</span>' + rcPlant(c) + '</td>';
  }
  // a block cell (the phone): every line of the cell, with its friction end or point
  function rcBlockCell(c) {
    var tip = rcCellTip(c);
    return (tip ? '<span class="mark rcv" tabindex="0" data-tip="' + esc(tip) + '">' : '<span class="rcv">') + c.lines.map(function (l) {
      return '<span class="rcl">' + (l.end ? '<span class="rcend">' + esc(l.end) + ':</span> ' : '') + esc(l.text) + '</span>';
    }).join('') + '</span>' + rcPlant(c);
  }
  function recipeStatesFold(sum) {
    var v = sum.along_coil_view && sum.along_coil_view.recipe_states;
    if (!v || !v.available) { return ''; }
    var open = S.openMore && S.openMore.rc_states;
    var h = '<details class="more rcstates" id="recipe-states" data-more="rc_states"' + (open ? ' open' : '') + '><summary>' + esc(v.title) + ': ' + esc(v.pass_name) + '</summary>';
    // the friction ends its values are named by, a point of the fold (issue 88, family 4)
    var pts = v.how_to_read_points;
    h += howTo(v.how_to_read, pts && pts.concat(v.ends_key || []), 'rc_states', v.title);
    h += '<p class="legend2">' + v.counts.map(function (c) { return chip(c.kind, c.words); }).join(' ') + '</p>';
    if (v.ends_key && !pts) { h += '<p class="small soft">' + esc(v.ends_key) + '</p>'; }
    if (v.waits_line) { h += '<p class="small soft">' + esc(v.waits_line) + '</p>'; }   // SPEC30 package 11
    h += rcStatesBlock(v);
    if (v.comparison && v.comparison.length) { h += '<p class="acbt">Your recipe values beside the tool\'s</p>' + rcList(v.comparison); }
    h += '<details class="actd"><summary>Every value, state by state</summary>' + v.lists.map(function (b) {
      return '<p class="acbt">' + esc(b.words) + '</p><ul class="small rcall">' + b.items.map(function (it) {
        return '<li>' + chip(it.kind, '') + '<b>' + esc(it.name) + '</b>: ' + esc(it.lines.map(function (l) { return (l.end ? l.end + ': ' : '') + l.text; }).join('; ')) + rcPlant(it) + '</li>';
      }).join('') + '</ul>';
    }).join('') + '</details>';
    return h + '<p class="small soft">' + esc(v.statement) + '</p></details>';
  }
  // SPEC28 package 9 (T3): the matrix and the phone's blocks with the table controls: rows kept
  // where mine differs, outside the window or no model; one friction end in place of "+1"; a
  // state pinned (its column marked, "Copy" copies it); a fixed header (06f_tables.js)
  function rcStatesBlock(v) {
    var sw = rcState(v), key = sw.key, pinOn = ctrlOn(key, 'pin_state');
    TBL[key] = {draw: function () { return rcStatesBlock(v); }, copy: function (el) { rcCopy(v, el); },
      say: function () { var s2 = rcState(v); return s2.rows.length + ' of ' + v.rows.length + ' rows shown.'; }};
    var h = '<div class="tblock" data-table="' + key + '">' + rcTools(v, sw);
    if (sw.pin) { var pc = v.columns.filter(function (c) { return c.id === sw.pin; })[0]; h += '<p class="pinline noprint"><span class="tag pin">pinned</span> <b>' + esc(pc.words) + '</b> <button type="button" class="btn link" data-tc="' + key + '" data-act="unpinstate" data-v="">Unpin</button></p>'; }
    // the wide screen: rows are the quantities, columns the states
    h += '<div class="rcmat"><table class="rctab"><caption class="sr">' + esc(v.title + ', ' + v.pass_name) + '</caption><thead><tr><th scope="col">Setting or value</th>' +
      v.columns.map(function (c) {
        var on = sw.pin === c.id;
        return '<th scope="col"' + (on ? ' class="rc-pin"' : '') + (c.short !== c.words ? ' title="' + esc(c.words) + '"' : '') + '>' + (pinOn ? '<button type="button" class="thpin" data-tc="' + key + '" data-act="pinstate" data-v="' + esc(c.id) + '" data-words="' + esc(c.words) + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc((on ? 'Unpin ' : 'Pin ') + c.words) + '">' + esc(c.short) + '</button>' : esc(c.short)) + '</th>';
      }).join('') + '</tr></thead><tbody>';
    sw.rows.forEach(function (r) {
      h += '<tr data-row="' + esc(r.id) + '"><th scope="row">' + esc(r.name) + (r.note ? '<span class="rcnote">' + esc(r.note) + '</span>' : '') + '</th>';
      if (r.every_state) {
        h += '<td class="rc-' + esc(r.every_state.kind) + ' rc-all" colspan="' + v.columns.length + '" data-col="every">' + '<span class="mark rcv" tabindex="0" data-tip="' + esc(rcCellTip(r.every_state)) + '">' +
          esc(r.every_state.lines.map(function (l) { return l.text; }).join('; ')) + ', every state</span>' + rcPlant(r.every_state) + '</td>';
      } else {
        h += v.columns.map(function (c) { return rcMatCell(r.cells[c.id], c.id, sw); }).join('');
      }
      h += '</tr>';
    });
    if (!sw.rows.length) { h += '<tr><td colspan="' + (v.columns.length + 1) + '" class="small soft">No row of the kind chosen.</td></tr>'; }
    h += '</tbody></table></div>';
    // the phone: one block per state, stacked; the same cells
    var keep = {}; sw.rows.forEach(function (r) { keep[r.id] = 1; });
    h += '<div class="rcblocks">' + v.blocks.map(function (b) {
      var on = sw.pin === b.id, items = b.items.filter(function (it) { return keep[it.id]; });
      return '<section class="rcblock' + (on ? ' rc-pin' : '') + '" data-col="' + esc(b.id) + '"><h4>' + (pinOn ? '<button type="button" class="thpin" data-tc="' + key + '" data-act="pinstate" data-v="' + esc(b.id) + '" data-words="' + esc(b.words) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(b.words) + (on ? ' <span class="tag pin">pinned</span>' : '') + '</button>' : esc(b.words)) + '</h4>' + (items.length ? '<dl>' + items.map(function (it) {
        var pick = rcLinesFor(it.cell, sw.end, sw.shorts);
        return '<div class="rcitem rc-' + esc(it.cell.kind) + '" data-row="' + esc(it.id) + '"><dt>' + esc(it.name) + '</dt><dd>' + (pick ? rcBlockCell({lines: pick, tip: it.cell.tip, plant: it.cell.plant}) : rcBlockCell(it.cell)) + '</dd></div>';
      }).join('') + '</dl>' : '<p class="small soft">' + (b.items.length ? 'No row of the kind chosen in this state.' : 'No value in this state.') + '</p>') + '</section>';
    }).join('') + '</div>';
    return h + '</div>';
  }
  // ------------------------------------------------------------------ a data sheet for the shopfloor (SPEC28 package 7b)
  // Two quiet links on the first step of each way in: "Get a data sheet" (a small dialog: the
  // groups to include and the form; POST /api/sheet/make answers with the file) and "Fill in from
  // a data sheet" (the file is read here and sent in base64 to POST /api/sheet/read, which
  // answers with the review). Nothing is applied before "Apply"; the accepted values then become
  // answers with their origin mark and the normal check runs. Every word and status comes from
  // the app (physicroll.band_sheet); the page counts only the answers it would replace.
  var SHEET_MAX_BYTES = 700 * 1024;
  var SHEET_TOO_LARGE = 'A data sheet is normally far smaller: check that you chose the right file.';
  var SHEET_FORMS = [['xlsx', 'Excel workbook (.xlsx)', 'to fill in on a computer or a phone'],
    ['json', 'JSON file (.json)', 'for scripts and SCADA exports'],
    ['html', 'A page to print (.html)', 'to fill in on paper; it is not read back']];
  function sheetLine() {
    return '<p class="sheetline noprint"><span class="small soft">Collecting the values away from the computer?</span> <span class="sl-links">' +
      '<button type="button" class="btn link" data-sheet-get="1">Get a data sheet</button><span class="soft sl-dot" aria-hidden="true">·</span>' +
      '<button type="button" class="btn link" data-sheet-fill="1">Fill in from a data sheet</button></span>' +
      '<input type="file" id="sheetfile" class="hidden" accept=".xlsx,.xlsm,.json,application/json,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel.sheet.macroEnabled.12" tabindex="-1" aria-hidden="true"></p>';
  }
  // the groups the dialog offers (band_sheet.group_choices): on the set-up path its three folds
  // of "Your mill" and "Your recipe values" first, then the add-on groups
  function sheetGroups() {
    var out = [], st = model().setup || {}, ad = model().addons || {};
    if (isSetup()) {
      (M.setup_mill_folds || []).forEach(function (g) { out.push({id: g.id, title: g.title, filled: !!(st[g.id] || {}).filled}); });
      (M.recipe_folds || []).forEach(function (g) { if (g.id === 'recipe_values') { out.push({id: g.id, title: g.title, filled: !!(st[g.id] || {}).filled}); } });
    }
    M.addon_groups.forEach(function (g) { out.push({id: g.id, title: g.title, filled: !!(ad[g.id] || {}).filled}); });
    return out;
  }
  function productName(pid) {
    var n = null;
    M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === pid) { n = p.name; } }); });
    return n;
  }
  // a dialog of the page's pattern: takes the focus, gives it back to the control used; Escape
  // closes it
  function sheetDialog(html, back, label) {
    var dlg = document.createElement('dialog');
    dlg.className = 'ask sheetdlg'; dlg.setAttribute('aria-labelledby', label);
    dlg.innerHTML = html;
    document.body.appendChild(dlg);
    dlg.closeIt = function () {
      if (dlg.open) { dlg.close(); } dlg.remove();
      if (back && back.isConnected && back.focus) { back.focus({preventScroll: true}); }
    };
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); dlg.closeIt(); });
    if (dlg.showModal) { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    return dlg;
  }
  function forLine() {
    var w = M.ways_in.filter(function (x) { return x.id === way(); })[0], pid = val('product');
    return '<p class="small">For: <strong>' + esc(w ? w.title : '') + '</strong> · starting point: <strong>' + esc(preset().label) +
      '</strong> · product: <strong>' + esc(pid ? productName(pid) || pid : 'not chosen') + '</strong></p>';
  }
  function openSheetGet(btn) {
    var gs = sheetGroups();
    var h = '<h2 id="sg-t">Get a data sheet</h2>' + forLine() +
      '<p class="small soft">It lists every value the app asks for these choices, with its meaning, unit and default. For other choices, change the form first.</p>' +
      '<fieldset class="sg-forms"><legend>Form</legend>' + SHEET_FORMS.map(function (f, i) {
        return '<label class="chk"><input type="radio" name="sg-form" value="' + f[0] + '"' + (i === 0 ? ' checked' : '') + '> ' + esc(f[1]) + ' <span class="small soft">' + esc(f[2]) + '</span></label>';
      }).join('') + '</fieldset>' +
      '<fieldset class="sg-groups"><legend>Add-on groups to include <button type="button" class="btn link" data-sg-all="1">Tick all</button></legend>' +
      '<p class="small soft">The questions of each step are always in. Ticked: the groups that already hold values.</p><ul>' +
      gs.map(function (g) { return '<li><label class="chk"><input type="checkbox" value="' + esc(g.id) + '"' + (g.filled ? ' checked' : '') + '> ' + esc(g.title) + '</label></li>'; }).join('') + '</ul></fieldset>' +
      '<p class="err" role="alert" id="sg-err"></p>' +
      '<div class="askbtns"><button type="button" class="btn" data-sg-no="1">Cancel</button><button type="button" class="btn primary" data-sg-yes="1">Download</button></div>';
    var dlg = sheetDialog(h, btn, 'sg-t');
    dlg.addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t) { return; }
      if (t.dataset.sgNo) { dlg.closeIt(); }
      else if (t.dataset.sgAll) { dlg.querySelectorAll('.sg-groups input').forEach(function (c) { c.checked = true; }); }
      else if (t.dataset.sgYes) { sheetDownload(dlg, t); }
    });
    dlg.querySelector('[data-sg-yes]').focus({preventScroll: true}); dlg.scrollTop = 0;
  }
  function sheetDownload(dlg, btn) {
    var groups = Array.prototype.slice.call(dlg.querySelectorAll('.sg-groups input:checked')).map(function (c) { return c.value; });
    var f = dlg.querySelector('input[name="sg-form"]:checked'), form = f ? f.value : 'xlsx';
    var b = body(); b.groups = groups; b.form = form;
    var err = dlg.querySelector('#sg-err');
    btn.disabled = true; btn.textContent = 'Making the sheet…'; err.textContent = '';
    postFile('/api/sheet/make', b).then(function (res) {
      btn.disabled = false; btn.textContent = 'Download';
      if (!res.blob) { err.textContent = res.text; return; }
      var a = document.createElement('a'); a.href = URL.createObjectURL(res.blob);
      a.download = 'data-sheet-' + way() + '.' + form;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000);
      dlg.closeIt(); announce('The data sheet was made: ' + a.download);
    }).catch(pageFailed);
  }
  // a POST whose answer is a file: {blob} or {text} (the app's refusal in its words)
  function postFile(path, b) {
    var ctl = window.AbortController ? new AbortController() : null, timer = null;
    var opt = {method: 'POST', headers: {'X-Band-App-Token': TOKEN, 'Content-Type': 'application/json'}, body: JSON.stringify(b)};
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, LIMIT_MS.other); }
    return fetch(path, opt).then(function (r) {
      if (r.ok) { return r.blob().then(function (x) { if (timer) { clearTimeout(timer); } connBack(); return {blob: x}; }); }
      return r.json().then(function (d) {
        if (timer) { clearTimeout(timer); }
        if (r.status === 403 && d && d.error && d.error.code === 'token') { return tokenRefused(); }
        return {text: (d.error || {}).text || 'The data sheet could not be made. Try again.'};
      }, function () { if (timer) { clearTimeout(timer); } return {text: 'The data sheet could not be made. Try again.'}; });
    }, function () { if (timer) { clearTimeout(timer); } connLost(); return {text: NO_ANSWER_TEXT}; });
  }
  function pickSheetFile() { var f = document.getElementById('sheetfile'); if (f) { f.click(); } }
  function readSheetFile(file) {
    if (!file) { return; }
    if (file.size > SHEET_MAX_BYTES) { alertBox(SHEET_TOO_LARGE); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var bytes = new Uint8Array(reader.result), bin = '';
      for (var i = 0; i < bytes.length; i += 8192) { bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192)); }
      var b = body(); b.file = window.btoa(bin);
      var req = ++S.openReq, rev = S.rev;
      api('POST', '/api/sheet/read', b).then(function (r) {
        if (req !== S.openReq) { return; }                 // a later file was chosen
        if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The data sheet could not be read. Choose the file again.'); return; }
        if (rev !== S.rev) { alertBox('The answers changed while the data sheet was being read. Choose the file again.'); return; }
        sheetReview(r.data);
      }).catch(pageFailed);
    };
    reader.readAsArrayBuffer(file);
  }
  // the answers the person gave that "Apply" would change (the page's own count, as askFirst's)
  function sheetReplaces(acc) {
    var n = 0;
    acc.forEach(function (a) {
      var k = a.id;
      if (!Q[k] || !S.touched[k] || (S.dependent && S.dependent[k])) { return; }
      var cur = val(k);
      if (same(cur, pv(k)) && (!Q[k].origin_tracked || (S.answers.origins[k] || 'preset') === 'preset')) { return; }
      if (same(cur, a.value) && (!Q[k].origin_tracked || S.answers.origins[k] === (a.origin || 'estimated'))) { return; }
      n += 1;
    });
    return n;
  }
  function sheetItems(list, accepted) {
    return '<ul>' + list.map(function (x) {
      return '<li><span class="sq">' + esc(x.question) + '</span> <span class="sv">' + esc(x.value_text || '(empty)') + '</span>' +
        (accepted ? (x.origin ? ' <span class="badge sm-' + esc(x.origin) + '">' + esc(x.origin) + '</span>' : '') :
          '<br><span class="small"><span class="sst">' + esc(x.status_words) + ':</span> ' + esc(x.reason) + '</span>') + '</li>';
    }).join('') + '</ul>';
  }
  function sheetReview(rv) {
    var c = rv.counts, sh = rv.sheet, n = sheetReplaces(rv.accepted);
    var can = rv.accepted.length > 0 || !!rv.case_name;
    var h = '<h2 id="sr-t">What the data sheet holds</h2>' +
      '<p class="small soft">Made by ' + esc(sh.tool_version || 'an earlier version') + (sh.made ? ' on ' + esc(sh.made) : '') + (sh.preset ? ' for ' + esc(sh.preset) : '') + (sh.product && sh.product !== 'not chosen' ? ', ' + esc(sh.product) : '') + '.</p>' +
      (rv.note ? '<p class="small soft sd-note" role="note">' + esc(rv.note) + '</p>' : '') +
      (rv.made_for ? '<p class="sd-warn" role="note">' + esc(rv.made_for) + ' The values are read for the current one; switch first if you want the other.</p>' : '') +
      '<p class="sd-counts"><strong>' + c.read + ' value' + (c.read === 1 ? '' : 's') + ' read, ' + c.look + ' need' + (c.look === 1 ? 's' : '') + ' a look, ' + c.unused + ' not used.</strong> <span class="small soft">' + c.empty + ' left empty.</span></p>' +
      (n ? '<p class="sd-replace">This replaces ' + answersWord(n) + ' you gave.</p>' : '') +
      (rv.case_name ? '<p class="small">Name of this case: <strong>' + esc(rv.case_name) + '</strong></p>' : '') +
      (rv.look.length ? '<details class="sd-list sd-look" open><summary>Need a look, not applied (' + rv.look.length + ')</summary>' + sheetItems(rv.look) + '</details>' : '') +
      (rv.unused.length ? '<details class="sd-list sd-unused"' + (rv.unused.length <= 6 ? ' open' : '') + '><summary>Not used (' + rv.unused.length + ')</summary>' + sheetItems(rv.unused) + '</details>' : '') +
      (rv.accepted.length ? '<details class="sd-list sd-acc"><summary>Will be filled in (' + rv.accepted.length + ')</summary>' + sheetItems(rv.accepted, true) + '</details>' : '<p class="small">Nothing to fill in.</p>') +
      '<div class="askbtns"><button type="button" class="btn" data-sd-no="1">' + (can ? 'Cancel' : 'Close') + '</button>' +
      (can ? '<button type="button" class="btn primary" data-sd-yes="1">Apply</button>' : '') + '</div>';
    var dlg = sheetDialog(h, document.querySelector('[data-sheet-fill]'), 'sr-t'), rev = S.rev;
    dlg.addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t) { return; }
      if (t.dataset.sdNo) { dlg.closeIt(); }
      else if (t.dataset.sdYes) {
        dlg.closeIt();
        if (rev !== S.rev) { alertBox('The answers changed while the review was open. Choose the file again.'); return; }
        applySheet(rv);
      }
    });
    (dlg.querySelector('[data-sd-yes]') || dlg.querySelector('[data-sd-no]')).focus({preventScroll: true}); dlg.scrollTop = 0;
  }
  function applySheet(rv) {
    var ids = rv.accepted.map(function (a) { return a.id; });
    rv.accepted.forEach(function (a) {
      if (!Q[a.id]) { return; }
      setVal(a.id, a.value, Q[a.id].origin_tracked ? {origin: a.origin || 'estimated', both: ids.indexOf(TWIN[a.id]) >= 0} : {});
    });
    if (rv.case_name) { S.answers.name = rv.case_name; }
    touch();
    S.sheetNote = {applied: rv.accepted.length, look: rv.look.filter(function (x) { return x.goto; }), lookAll: rv.look.length};
    render();
    var nt = document.getElementById('sheetnote'); if (nt) { nt.focus({preventScroll: true}); nt.scrollIntoView({block: 'nearest'}); }
    checkNow().catch(pageFailed);
  }
  // after "Apply": what was filled in, and each value that needs a look with "Go to the question"
  function sheetNoteHtml() {
    var n = S.sheetNote;
    if (!n) { return ''; }
    return '<div class="sheetnote" id="sheetnote" tabindex="-1" role="status"><p><strong>Filled in ' + n.applied + ' value' + (n.applied === 1 ? '' : 's') + ' from the data sheet.</strong>' +
      (n.lookAll ? ' ' + n.lookAll + ' need' + (n.lookAll === 1 ? 's' : '') + ' a look and ' + (n.lookAll === 1 ? 'was' : 'were') + ' not applied' + (n.look.length ? ':' : '.') : ' Their marks say where each comes from.') + '</p>' +
      (n.look.length ? '<ul>' + n.look.map(function (x) {
        return '<li><span class="sq">' + esc(x.question) + '</span> <button type="button" class="btn link" data-goto="' + esc(x.goto) + '">Go to the question</button><br><span class="small">' + esc(x.reason) + '</span></li>';
      }).join('') + '</ul>' : '') + '<button type="button" class="btn link sn-close" data-sheet-note-close="1">Close this note</button></div>';
  }
  // ------------------------------------------------------------------ interactive tables (SPEC28 package 9)
  // One small hand-written helper for the tables of the results (A3: no table library). A table
  // draws a control only when band_plain.RESULT_CONTROLS (meta.result_controls) lists that table
  // for the control (A5): a control the owner finds noise is dropped by deleting its row there.
  // Sorting, filters, copy and CSV read the typed values of the summary (package 8), never its
  // words; every number shown or exported is the summary's own (R4: nothing is computed or
  // converted here). With no control used, every table reads as before. State per table in
  // S.tables[key]: kept over a redraw, a resize and the opening of another run.
  S.tables = {};
  S.ix = {pass: null};                    // the pinned pass (package 10 marks it in its charts)
  var TBL = {};                           // key -> {draw: html of the block, body, copy, csv}
  function ctrlOn(table, id) {
    var list = (M && M.result_controls) || [];
    for (var i = 0; i < list.length; i++) { if (list[i].id === id) { return (list[i].tables || []).indexOf(table) >= 0; } }
    return false;
  }
  function tst(key) {
    var t = S.tables[key];
    if (!t) { t = S.tables[key] = {sort: null, filter: {}, q: '', hide: {}, end: null, pin: null, open: false, cell: null, picked: [], comparing: false}; }
    return t;
  }
  // the filter values in force: those chosen that this table offers now (a value chosen on
  // another run that this one does not have is not applied)
  function activeOf(st, offered) { return offered.filter(function (k) { return st.filter[k]; }); }
  function narrowView() { return !!(window.matchMedia && window.matchMedia('(max-width: 860px)').matches); }
  function tchip(key, act, v, on, label, extra) {
    return '<button type="button" class="tchip' + (on ? ' on' : '') + '" data-tc="' + esc(key) + '" data-act="' + act + '" data-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (extra || '') + '>' + label + '</button>';
  }
  function tbtn(key, act, label, extra) {
    return '<button type="button" class="btn small tbtn" data-tc="' + esc(key) + '" data-act="' + act + '" data-v=""' + (extra || '') + '>' + label + '</button>';
  }
  function tgroup(label, inner) {
    return inner ? '<div class="tgrp" role="group" aria-label="' + esc(label) + '"><span class="tlab" aria-hidden="true">' + esc(label) + '</span>' + inner + '</div>' : '';
  }
  // the quiet fold "Table tools" above a table; closed by default, its state kept
  function toolsHtml(key, groups) {
    var parts = groups.filter(Boolean);
    if (!parts.length) { return ''; }
    var st = tst(key);
    return '<details class="ttools noprint" data-tfold="' + esc(key) + '"' + (st.open ? ' open' : '') + '><summary>Table tools</summary><div class="tbar">' + parts.join('') + '</div></details>';
  }
  // the line that says what a control changed (only while one is in force), with "Show all"
  function activeLine(key, bits) {
    var b = bits.filter(Boolean);
    if (!b.length) { return ''; }
    return '<p class="tactive noprint">' + esc(b.join('; ')) + '. <button type="button" class="btn link" data-tc="' + esc(key) + '" data-act="clear" data-v="">Show all, in the app\'s order</button></p>';
  }
  function shownWords(n, total, noun) { return n === total ? '' : 'Showing ' + n + ' of ' + total + ' ' + noun; }
  function sortTh(key, v, label, st, natural, cls) {
    // a sort button in a column head; aria-sort says the order in force
    var on = st.sort === v;
    return '<th scope="col"' + (cls ? ' class="' + cls + '"' : '') + ' aria-sort="' + (on ? natural : 'none') + '"><button type="button" class="thsort" data-tc="' + esc(key) + '" data-act="sort" data-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(label) +
      '<span class="sarr" aria-hidden="true">' + (on ? (natural === 'ascending' ? ' ▲' : ' ▼') : ' ↕') + '</span></button></th>';
  }
  // a stable sort by a number (rows without one keep their order, after the others)
  function sortBy(list, num, desc) {
    return list.map(function (x, i) { return {x: x, i: i, v: num(x)}; }).sort(function (a, b) {
      var av = isNum(a.v), bv = isNum(b.v);
      if (av && bv && a.v !== b.v) { return desc ? b.v - a.v : a.v - b.v; }
      if (av !== bv) { return av ? -1 : 1; }
      return a.i - b.i;
    }).map(function (o) { return o.x; });
  }
  function textHit(q, parts) {
    var t = String(q || '').trim().toLowerCase();
    if (!t) { return true; }
    var all = parts.join(' ').toLowerCase();
    return t.split(/\s+/).every(function (w) { return all.indexOf(w) >= 0; });
  }

  // ------------------------------------------------------------------ copy and CSV
  // "Copy" uses the clipboard where the browser offers it; where it does not (or refuses), the
  // text is shown selected in a box under the tools, to copy with Ctrl+C
  function copyText(text, el, what) {
    function done() { announce('Copied ' + what + '.'); markDone(el, 'Copied'); }
    function fallback() { copyBox(text, el, what); }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, fallback); return; }
    } catch (err) { /* no clipboard here */ }
    fallback();
  }
  function copyBox(text, el, what) {
    var host = el && el.closest('[data-table]'), old = host && host.querySelector('.copybox');
    if (old) { old.remove(); }
    var box = document.createElement('div');
    box.className = 'copybox noprint'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Text to copy: ' + what);
    box.innerHTML = '<p class="small">The clipboard is not available here. The text is selected below: press Ctrl+C (on a Mac ⌘C) to copy it.</p><textarea readonly rows="6"></textarea><p><button type="button" class="btn small" data-copy-close="1">Close</button></p>';
    box.querySelector('textarea').value = text;
    var tools = host && host.querySelector('.ttools');
    if (tools && tools.parentNode) { tools.parentNode.insertBefore(box, tools.nextSibling); } else if (el && el.parentNode) { el.parentNode.appendChild(box); } else { return; }
    var ta = box.querySelector('textarea');
    ta.focus({preventScroll: true}); ta.select();
    var ok = false;
    try { ok = document.execCommand && document.execCommand('copy'); } catch (err) { ok = false; }
    if (ok) { box.querySelector('p').textContent = 'Copied with the browser\'s own copy. The text is below as well.'; }
    announce(ok ? 'Copied ' + what + '.' : 'The text is selected: press Ctrl+C to copy it.');
  }
  document.addEventListener('click', function (e) {
    var c = e.target.closest && e.target.closest('[data-copy-close]');
    if (!c) { return; }
    var box = c.closest('.copybox'), host = box.closest('[data-table]');
    box.remove();
    var b = host && host.querySelector('[data-act="copy"]'); if (b) { b.focus({preventScroll: true}); }
  });
  function markDone(el, word) {
    if (!el) { return; }
    el.setAttribute('data-done', word);
    setTimeout(function () { if (el.isConnected) { el.removeAttribute('data-done'); } }, 2500);
  }
  // CSV (O21): UTF-8 with a byte-order mark (Excel opens it as UTF-8), comma separated, "." as the
  // decimal point, a header row with the units; numbers stay numbers; a text cell that starts
  // with =, +, -, @ (or a tab or a carriage return) gets a leading ' so no spreadsheet takes it
  // for a formula
  function csvCell(x) {
    if (x === null || x === undefined) { return ''; }
    if (typeof x === 'number') { return isFinite(x) ? String(x) : ''; }
    var s = String(x);
    if (/^[=+\-@\t\r]/.test(s)) { s = "'" + s; }
    if (/[",\r\n]/.test(s)) { s = '"' + s.replace(/"/g, '""') + '"'; }
    return s;
  }
  function csvText(head, rows) {
    return '\ufeff' + [head].concat(rows).map(function (r) { return r.map(csvCell).join(','); }).join('\r\n') + '\r\n';
  }
  function saveText(name, text, type) {
    var a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], {type: type}));
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function fileStem(what) {
    var n = (S.run && S.run.name) || 'band';
    return (n + '-' + what).replace(/[^A-Za-z0-9_.-]+/g, '-').replace(/-+/g, '-').slice(0, 120);
  }
  function csvSave(key, what, head, rows, el) {
    saveText(fileStem(what) + '.csv', csvText(head, rows), 'text/csv;charset=utf-8');
    announce('Downloaded ' + rows.length + ' rows as a CSV file.');
    markDone(el, 'Saved');
  }

  // ------------------------------------------------------------------ actions and redraws
  // a table is one block [data-table=key]; a control redraws that block only (the rest of the
  // page and the focus stay; the focus goes back to the same control)
  function tableRedraw(key, back) {
    var el = document.querySelector('[data-table="' + key + '"]'), t = TBL[key];
    if (!el || !t) { return; }
    // a tools fold opened just before (its toggle event not yet handled) is not drawn closed
    // again (found with SPEC30 package 10); a state already set is kept as it is
    el.querySelectorAll('[data-tfold]').forEach(function (d) { var s0 = tst(d.getAttribute('data-tfold')); if (d.open && !s0.open) { s0.open = true; } });
    var y = window.scrollY;
    var wrap = document.createElement('div'); wrap.innerHTML = t.draw();
    var fresh = wrap.firstElementChild;
    if (!fresh) { return; }
    el.parentNode.replaceChild(fresh, el);
    if (fresh.closest('.result')) { chartStops(fresh); }
    if (t.after) { t.after(fresh); }
    var f = back ? fresh.querySelector(back) : null;
    if (!f && back) { f = fresh.querySelector('.ttools > summary'); }
    if (f) { f.focus({preventScroll: true}); }
    window.scrollTo(0, y);
    if (key === 'limits') { m3dsTable(); }        // issue 97: the model follows the pass chosen
  }
  function backSel(el) {
    if (!el) { return null; }
    var a = el.getAttribute('data-act'), v = el.getAttribute('data-v'), k = el.getAttribute('data-tc');
    if (el.hasAttribute('data-tsearch')) { return '[data-tsearch="' + k + '"]'; }
    return '[data-tc="' + k + '"][data-act="' + a + '"][data-v="' + String(v === null ? '' : v).replace(/["\\]/g, '\\$&') + '"]';
  }
  function tableAct(key, act, v, el) {
    var st = tst(key), t = TBL[key];
    if (act === 'copy') { if (t && t.copy) { t.copy(el); } return; }
    if (act === 'csv') { if (t && t.csv) { t.csv(el); } return; }
    if (t && t.act && t.act(act, v, el) === true) { return; }       // a table's own action
    if (act === 'sort') { st.sort = st.sort === v ? null : v; }
    else if (act === 'filter') { if (v === '') { st.filter = {}; } else { st.filter[v] = !st.filter[v]; } }
    else if (act === 'end') { st.end = v || null; }
    else if (act === 'col') { st.hide[v] = !st.hide[v]; }
    else if (act === 'pinstate') { st.pin = st.pin === v ? null : v; announce(st.pin ? 'State pinned: ' + (el.getAttribute('data-words') || v) + '.' : 'No state pinned.'); }
    else if (act === 'unpinstate') { st.pin = null; announce('No state pinned.'); }
    else if (act === 'clear') { st.sort = null; st.filter = {}; st.q = ''; st.end = null; st.hide = {}; announce('All rows shown, in the app\'s order.'); }
    else { return; }
    tableRedraw(key, act === 'clear' ? '.ttools > summary' : backSel(el));
    if (act !== 'clear' && t && t.say) { announce(t.say()); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-tc]');
    if (!t || t.tagName === 'INPUT') { return; }
    e.preventDefault();
    tableAct(t.getAttribute('data-tc'), t.getAttribute('data-act'), t.getAttribute('data-v'), t);
  });
  document.addEventListener('toggle', function (e) {
    var d = e.target;
    if (d.getAttribute && d.getAttribute('data-tfold')) { tst(d.getAttribute('data-tfold')).open = d.open; }
  }, true);
  // a search box redraws the rows only (the box keeps the focus and what is typed)
  document.addEventListener('input', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-tsearch')) { return; }
    var key = t.getAttribute('data-tsearch'), st = tst(key), tb = TBL[key];
    st.q = t.value;
    var body = document.querySelector('[data-tbody="' + key + '"]');
    if (body && tb && tb.body) { body.innerHTML = tb.body(); if (tb.say) { announceSoon(tb.say()); } }
  });
  var sayT = null;
  function announceSoon(text) { clearTimeout(sayT); sayT = setTimeout(function () { announce(text); }, 600); }
  // the checkbox of a run to compare (T8) is a real checkbox
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-tpick')) { return; }
    var key = t.getAttribute('data-tpick'), st = tst(key), id = t.value;
    st.picked = st.picked.filter(function (x) { return x !== id; });
    if (t.checked) { st.picked.push(id); }
    if (st.picked.length > 2) { st.picked = st.picked.slice(-2); }
    tableRedraw(key, '[data-tpick="' + key + '"][value="' + id + '"]');
    announce(st.picked.length === 2 ? 'Two runs selected: press "Compare the two".' : st.picked.length + ' of 2 runs selected.');
  });

  // ------------------------------------------------------------------ the set-up view, asked with the answers
  // "Show the set-up result" (A4): in the run bar of the set-up path, beside the quick or
  // detailed choice, on both set-up steps; a display choice (meta.display_questions), sent as
  // display.setup_view beside the answers and never in them; kept with the unsent answers and
  // the default of the next run
  function setupViewQ() { return ((M && M.display_questions) || []).filter(function (x) { return x.id === 'setup_view'; })[0] || null; }
  function setupViewNow() {
    var q = setupViewQ(), ok = q ? q.choices.map(function (c) { return c.value; }) : [];
    return ok.indexOf(S.setupView) >= 0 ? S.setupView : q ? q.default : 'both';
  }
  function setupViewPick() {
    var q = setupViewQ();
    if (!q || !isSetup()) { return ''; }
    var cur = setupViewNow();
    return '<span class="vpick"><label for="f-setup-view"><span class="nx-long">' + esc(q.wording) + '</span><span class="nx-short">Show</span></label>' +
      '<select id="f-setup-view" data-setup-pref="1" title="' + esc(q.help) + '">' + q.choices.map(function (c) {
        return '<option value="' + esc(c.value) + '"' + (c.value === cur ? ' selected' : '') + '>' + esc(c.label) + '</option>';
      }).join('') + '</select></span>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-setup-pref')) { return; }
    S.setupView = t.value; schedulePersist();
  });

  // ------------------------------------------------------------------ T1: how close each limit is
  // The set-up result pass by pass, as the whole route, or both (A4): the view chosen with the
  // answers (the run's view_pref), changeable at the top of the card (route_view), remembered
  // for the run. A run stored without it opens as "both" (O26).
  function displayChoices() {
    var q = ((M && M.display_questions) || []).filter(function (x) { return x.id === 'setup_view'; })[0];
    return q ? q.choices : [];
  }
  function limitsView(v) {
    if (!v.route_matrix || !v.route_matrix.rows || !displayChoices().length) { return 'pass'; }   // an older summary: today's card
    var p = S.run && S.run.view_pref;
    return ['pass', 'route', 'both'].indexOf(p) >= 0 ? p : 'both';
  }
  function viewSwitch(v, view) {
    if (!ctrlOn('limits', 'route_view') || !v.route_matrix || !v.route_matrix.rows) { return ''; }
    var cs = displayChoices();
    if (!cs.length) { return ''; }
    return '<div class="vswitch noprint" role="radiogroup" aria-label="Show the set-up result"><span class="vlab" aria-hidden="true">Show</span><span class="seg vseg">' + cs.map(function (c) {
      return '<label><input type="radio" name="setup-view" data-setup-view="' + esc(c.value) + '"' + (view === c.value ? ' checked' : '') + '>' + esc(c.short || c.label) + '</label>';
    }).join('') + '</span></div>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-setup-view') || !t.checked || !S.run) { return; }
    var v = t.getAttribute('data-setup-view'), run = S.run;
    run.view_pref = v;
    tableRedraw('limits', 'input[data-setup-view="' + v + '"]');
    announce('Shown: ' + (displayChoices().filter(function (c) { return c.value === v; })[0] || {label: v}).label + '.');
    // remembered for the run (no engine run); a refusal leaves the page as it is
    api('POST', '/api/runs/' + run.id + '/view', {setup_view: v}).then(function () { /* kept */ }).catch(pageFailed);
  });
  function passOfId(v, id) { return v.passes.filter(function (p) { return p.pass_id === id; })[0] || null; }
  function passIdOf(v, label) { var p = v.passes.filter(function (x) { return x.label === label; })[0]; return p ? p.pass_id : null; }
  // a pass's rows as the pass table shows them (margin rows), by check id
  function rowsByPass(v) {
    var out = {};
    v.passes.forEach(function (p) { var m = out[p.pass_id] = {}; p.groups.forEach(function (g) { g.rows.forEach(function (r) { m[r.id || r.class_id] = r; }); }); });
    return out;
  }
  function rowShare(r) {
    var n = r.num || {};
    if (isNum(n.share_lo) && isNum(n.share_hi)) { return Math.min(n.share_lo, n.share_hi); }
    return isNum(n.share_lo) ? n.share_lo : isNum(n.share_hi) ? n.share_hi : null;
  }
  var LIMIT_KINDS = ['outside', 'close', 'depends', 'within', 'state'];
  var KIND_SHORT = {outside: 'outside', close: 'close', depends: 'depends', within: 'within', state: 'not judged', not_assessed: 'not assessed', no_comparison: 'no comparison'};
  function limitsKinds(v) {
    var n = {};
    v.passes.forEach(function (p) { p.groups.forEach(function (g) { g.rows.forEach(function (r) { n[r.kind] = (n[r.kind] || 0) + 1; }); }); });
    return n;
  }
  function limitsTools(v, view) {
    var key = 'limits', st = tst(key), n = limitsKinds(v), kinds = LIMIT_KINDS.filter(function (k) { return n[k]; });
    var g = [];
    if (ctrlOn(key, 'sort')) { g.push(tgroup('Order', tchip(key, 'sort', 'share', st.sort === 'share', 'Closest margin first'))); }
    if (ctrlOn(key, 'filter_status') && kinds.length > 1) {
      g.push(tgroup('Show only', kinds.map(function (k) { return tchip(key, 'filter', k, !!st.filter[k], scMark(k) + esc(KIND_SHORT[k]) + ' <span class="n">' + n[k] + '</span>', ' title="' + esc((v.legend.filter(function (l) { return l.kind === k; })[0] || {}).words || '') + '"'); }).join('')));
    }
    var out = [];
    if (ctrlOn(key, 'copy')) { out.push(tbtn(key, 'copy', 'Copy')); }
    if (ctrlOn(key, 'csv')) { out.push(tbtn(key, 'csv', 'Download CSV')); }
    if (out.length) { g.push(tgroup('Take the rows', out.join(''))); }
    return toolsHtml(key, g);
  }
  function limitsActive(v) {
    var st = tst('limits'), n = limitsKinds(v), act = activeOf(st, LIMIT_KINDS.filter(function (k) { return n[k]; }));
    var bits = [];
    if (act.length && ctrlOn('limits', 'filter_status')) { bits.push('Showing only rows ' + act.map(function (k) { return KIND_SHORT[k]; }).join(' or ')); }
    if (st.sort === 'share' && ctrlOn('limits', 'sort')) { bits.push('closest margin first'); }
    return activeLine('limits', bits);
  }
  function pinLine(v) {
    if (!ctrlOn('limits', 'pin_pass') || !S.ix.pass) { return ''; }
    var p = passOfId(v, S.ix.pass);
    if (!p) { return ''; }
    return '<p class="pinline noprint"><span class="tag pin">pinned</span> <b>' + esc(p.pass_name) + '</b> <button type="button" class="btn link" data-tc="limits" data-act="unpin" data-v="">Unpin</button></p>';
  }
  // the rows of one pass after the filter and the sort (the pass table keeps its groups unless
  // sorted: then one list, closest margin first)
  function limitsRows(rows) {
    var st = tst('limits'), kinds = LIMIT_KINDS.filter(function (k) { return rows.some(function (r) { return r.kind === k; }); });
    var act = ctrlOn('limits', 'filter_status') ? LIMIT_KINDS.filter(function (k) { return st.filter[k]; }) : [];
    var out = act.length ? rows.filter(function (r) { return act.indexOf(r.kind) >= 0; }) : rows.slice();
    if (st.sort === 'share' && ctrlOn('limits', 'sort')) { out = sortBy(out, rowShare); }
    return out;
  }
  function limitsSorted() { return tst('limits').sort === 'share' && ctrlOn('limits', 'sort'); }
  function limitsFiltered() { var st = tst('limits'); return ctrlOn('limits', 'filter_status') && LIMIT_KINDS.some(function (k) { return st.filter[k]; }); }

  // the whole route: checks as rows, passes as columns (route_matrix, package 8); each cell the
  // status mark and the margin bar of that pass's row (its words and tooltip are the row's)
  function routeRows(v) {
    var rm = v.route_matrix, by = rowsByPass(v), titles = {};
    v.passes.forEach(function (p) { p.groups.forEach(function (g) { titles[g.id] = g.title; }); });
    return rm.rows.map(function (r, i) {
      var cells = rm.columns.map(function (c, j) {
        var cell = (rm.cells[i] || [])[j] || null, row = cell && cell.class_id ? (by[c.pass_id] || {})[cell.class_id] || null : null;
        return {pass_id: c.pass_id, cell: cell, row: row};
      });
      return {id: r.id, name: r.name, group: r.group, gtitle: titles[r.group] || 'Other', cells: cells, order: i};
    });
  }
  function routeKey(r) {
    // the closest margin of a check over the route (on the pinned pass when one is pinned)
    var best = null;
    r.cells.forEach(function (c) {
      if (!c.cell || (S.ix.pass && ctrlOn('limits', 'pin_pass') && c.pass_id !== S.ix.pass)) { return; }
      var x = c.cell, s = isNum(x.share_lo) && isNum(x.share_hi) ? Math.min(x.share_lo, x.share_hi) : isNum(x.share_lo) ? x.share_lo : isNum(x.share_hi) ? x.share_hi : null;
      if (s === null && x.kind === 'outside') { s = -1e9; }
      if (s !== null && (best === null || s < best)) { best = s; }
    });
    return best;
  }
  function routeShown(v) {
    var st = tst('limits'), rows = routeRows(v);
    var act = ctrlOn('limits', 'filter_status') ? LIMIT_KINDS.filter(function (k) { return st.filter[k]; }) : [];
    if (act.length) { rows = rows.filter(function (r) { return r.cells.some(function (c) { return c.cell && act.indexOf(c.cell.kind) >= 0; }); }); }
    if (limitsSorted()) { rows = sortBy(rows, routeKey); }
    return rows;
  }
  function cellWords(c) {
    if (!c.cell) { return 'not checked on this pass'; }
    return c.row ? c.row.tip : (c.cell.text || KIND_SHORT[c.cell.kind] || '');
  }
  function cellInner(c) {
    if (!c.cell) { return '<span class="nw" aria-hidden="true">–</span>'; }
    var k = c.cell.kind, mk = '<span class="cmk k-' + esc(k) + '">' + scMark(k) + '</span>';
    if (c.row && c.row.ends && c.row.ends.length) { return mk + '<span class="nw">two ends</span>'; }
    if (c.row && c.row.bar) { return mk + marginBar(c.row); }
    return mk + '<span class="nw">' + esc(k === 'state' && c.row && c.row.short ? c.row.short.status : KIND_SHORT[k] || '') + '</span>';
  }
  function passHeadWords(p) {
    var n = String(p.pass_name || ''), pre = p.short + ', ';
    return n.indexOf(pre) === 0 ? n.slice(pre.length) : n === p.short ? '' : n;
  }
  function routeTable(v, rows) {
    var key = 'limits', st = tst(key), pinOn = ctrlOn(key, 'pin_pass');
    var cols = v.route_matrix.columns.map(function (c) { return passOfId(v, c.pass_id) || {pass_id: c.pass_id, short: c.pass_id, pass_name: c.pass_id, counts: []}; });
    var h = '<div class="rmatw"><table class="rmat"><caption class="sr">How close each limit is: the checks as rows, the passes as columns</caption><thead><tr>' +
      (ctrlOn(key, 'sort') ? sortTh(key, 'share', 'Check', st, 'ascending', 'c0') : '<th scope="col" class="c0">Check</th>');
    cols.forEach(function (p) {
      var pin = pinOn && S.ix.pass === p.pass_id;
      h += '<th scope="col" class="ph' + (pin ? ' pinned' : '') + '"><button type="button" class="phead" data-tc="' + key + '" data-act="' + (pinOn ? 'pin' : 'selpass') + '" data-v="' + esc(p.pass_id) + '"' + (pinOn ? ' aria-pressed="' + (pin ? 'true' : 'false') + '"' : '') +
        ' aria-label="' + esc((pinOn ? (pin ? 'Unpin ' : 'Pin ') : 'Open ') + p.pass_name + ': ' + countsWords(p.counts || [])) + '"><span class="pt">' + esc(p.short) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</span><span class="pg">' + esc(passHeadWords(p)) + '</span>' +
        '<span class="pc" aria-hidden="true">' + countsHtml(p.counts || []) + '</span></button></th>';
    });
    h += '</tr></thead><tbody>';
    var lastG = null;
    rows.forEach(function (r) {
      if (!limitsSorted() && r.group !== lastG) { lastG = r.group; h += '<tr class="gh"><th colspan="' + (cols.length + 1) + '" scope="colgroup">' + esc(r.gtitle) + '</th></tr>'; }
      h += '<tr data-row="' + esc(r.id) + '"><th scope="row" class="c0">' + esc(r.name) + '</th>' + r.cells.map(function (c) {
        var p = passOfId(v, c.pass_id), pin = pinOn && S.ix.pass === c.pass_id;
        return '<td class="' + (pin ? 'pinned' : '') + '" data-col="' + esc(c.pass_id) + '"><span class="rcell mark" tabindex="0" data-tip="' + esc((p ? p.short + ': ' : '') + cellWords(c)) + '" aria-label="' + esc((p ? p.pass_name + ': ' : '') + cellWords(c)) + '">' + cellInner(c) + '</span></td>';
      }).join('') + '</tr>';
    });
    if (!rows.length) { h += '<tr><td colspan="' + (cols.length + 1) + '" class="small soft">No check is of the kind chosen.</td></tr>'; }
    // issue 95: the strip break indicators, a group of their own at the end (06k_breaks.js)
    return h + breakTableRows(v, cols) + '</tbody></table></div>' + breakFootHtml(v) + outputRouteHtml(v) + afterMillHtml(v);
  }
  // the phone: one block per check, the passes as a row of marks that open their cell
  function routeBlocks(v, rows) {
    var key = 'limits', st = tst(key), pinOn = ctrlOn(key, 'pin_pass');
    if (!rows.length) { return '<p class="small soft">No check is of the kind chosen.</p>'; }
    return '<ul class="cblocks">' + rows.map(function (r) {
      var open = st.cell && st.cell.split('|')[0] === r.id ? st.cell.split('|')[1] : null;
      var oc = open ? r.cells.filter(function (c) { return c.pass_id === open; })[0] : null;
      return '<li class="cblock" data-row="' + esc(r.id) + '"><p class="cbn">' + esc(r.name) + '</p><div class="cmarks" role="group" aria-label="' + esc(r.name + ', pass by pass') + '">' + r.cells.map(function (c) {
        var p = passOfId(v, c.pass_id), k = c.cell ? c.cell.kind : 'none', pin = pinOn && S.ix.pass === c.pass_id;
        return '<button type="button" class="cmark' + (pin ? ' pinned' : '') + '" data-tc="' + key + '" data-act="cell" data-v="' + esc(r.id + '|' + c.pass_id) + '" aria-expanded="' + (open === c.pass_id ? 'true' : 'false') + '" aria-label="' + esc((p ? p.pass_name : c.pass_id) + ': ' + cellWords(c)) + '">' +
          (c.cell ? '<span class="cmk k-' + esc(k) + '">' + scMark(k) + '</span>' : '<span class="cmk none" aria-hidden="true">–</span>') + '<span class="pl">' + esc(p ? p.short : c.pass_id) + '</span></button>';
      }).join('') + '</div>' + (oc ? '<div class="cdet">' + (oc.row ? '<ul class="srows">' + rowHtml(oc.row) + '</ul>' : '<p class="small">' + chip(oc.cell ? oc.cell.kind : 'not_assessed', '') + esc(cellWords(oc)) + '</p>') + '</div>' : '') + '</li>';
    }).join('') + '</ul>' + breakBlocks(v) + outputRouteHtml(v) + afterMillHtml(v);
  }
  function routePart(v, routeOnly) {
    var rows = routeShown(v), st = tst('limits');
    var h = narrowView() ? routeBlocks(v, rows) : routeTable(v, rows);
    if (!routeOnly) { return h; }
    // the whole route only: a click on a column head opens that pass's rows under the matrix
    var sel = st.open ? v.passes.filter(function (p) { return p.label === st.open; })[0] : null;
    if (sel) {
      h += '<details class="more routepass" open data-routepass="1"><summary>' + esc(sel.pass_name) + ': its rows</summary>' + passBodyHtml(v, sel) + '</details>';
    } else if (!narrowView()) { h += '<p class="small soft noprint">Select a pass at the head of a column to see its rows here.</p>'; }
    if (v.route_rows.length) {
      var rr = limitsRows(v.route_rows);
      h += '<h4 class="grp">The route and the final gauge</h4>' + (rr.length ? '<ul class="srows">' + rr.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : '<p class="small soft">No row of this kind.</p>');
    }
    return h;
  }
  // T1 copy: the rows shown, pass by pass, in words; CSV: the same rows with their numbers
  function limitsAllRows(v) {
    var out = [];
    v.passes.forEach(function (p) {
      var rs = []; p.groups.forEach(function (g) { rs = rs.concat(g.rows); });
      limitsRows(rs).forEach(function (r) { out.push({pass: p.short, r: r}); });
    });
    limitsRows(v.route_rows).forEach(function (r) { out.push({pass: 'route', r: r}); });
    return out;
  }
  function limitsCopy(v, el) {
    var lines = [], last = null;
    limitsAllRows(v).forEach(function (x) {
      if (x.pass !== last) { last = x.pass; lines.push(x.pass === 'route' ? 'The route and the final gauge' : (passOfId(v, x.r.pass_id) || {pass_name: x.pass}).pass_name); }
      var r = x.r;
      lines.push('- ' + r.name + ': ' + r.status_words + (r.value ? '; ' + r.value + ' against ' + r.limit : r.limit ? '; limit ' + r.limit : '') + (r.margin ? '; ' + r.margin : ''));
    });
    copyText(lines.join('\n') + '\n', el, 'the rows of the table');
  }
  var LIMITS_CSV_HEAD = ['Pass', 'Check', 'Status', 'Value', 'Value (SI)', 'Value, second estimate (SI)', 'Value unit (SI)',
    'Limit', 'Limit (SI)', 'Limit, upper (SI)', 'Limit unit (SI)', 'Margin', 'Margin (SI)', 'Margin, second estimate (SI)', 'Margin unit (SI)',
    'Share of the limit, low (fraction)', 'Share of the limit, high (fraction)'];
  function pairOf(n, one, two) {
    var r = n[two];
    return Array.isArray(r) && r.length === 2 ? [r[0], r[1]] : [isNum(n[one]) ? n[one] : null, null];
  }
  function limitsCsv(v, el) {
    var rows = limitsAllRows(v).map(function (x) {
      var r = x.r, n = r.num || {}, val = pairOf(n, 'value', 'value_range'), lim = pairOf(n, 'limit', 'limit_range'), mg = pairOf(n, 'margin', 'margin_range');
      return [x.pass === 'route' ? 'route' : r.pass_id || x.pass, r.name, r.status_words, r.value || '', val[0], val[1], n.unit || '',
        r.limit || '', lim[0], lim[1], n.limit_unit || '', r.margin || '', mg[0], mg[1], n.margin_unit || '',
        isNum(n.share_lo) ? n.share_lo : null, isNum(n.share_hi) ? n.share_hi : null];
    });
    csvSave('limits', 'set-up-limits', LIMITS_CSV_HEAD, rows, el);
  }
  function limitsSay(v) {
    var st = tst('limits'), n = limitsAllRows(v).length;
    return n + ' rows shown' + (limitsSorted() ? ', closest margin first' : '') + '.' + (S.ix.pass && ctrlOn('limits', 'pin_pass') ? ' Pinned: ' + ((passOfId(v, S.ix.pass) || {}).pass_name || S.ix.pass) + '.' : '');
  }
  // a pass tab chosen (a click or the arrow keys, or a pass named above the card): its tab
  // opens, and the pass is pinned (its column of the whole route is marked)
  function pickPassTab(label) {
    S.setupPass = label;
    var v = S.summary && S.summary.setup_view;
    if (!v || !v.passes || !ctrlOn('limits', 'pin_pass')) { return; }
    var id = passIdOf(v, label);
    if (id && S.ix.pass !== id) { S.ix.pass = id; announce('Pass ' + ((passOfId(v, id) || {}).short || id) + ' pinned.'); ixPassChanged(); }
  }
  // the pinned pass: set by a column head of the whole route or by a pass tab; the tab of that
  // pass opens; announced; "Unpin" or Escape clears it
  function pinPass(v, id, toggle) {
    var p = passOfId(v, id);
    if (!p) { return; }
    S.setupPass = p.label;
    if (ctrlOn('limits', 'pin_pass')) {
      S.ix.pass = toggle && S.ix.pass === id ? null : id;
      announce(S.ix.pass ? 'Pass ' + p.short + ' pinned.' : 'No pass pinned.');
      ixPassChanged();
    }
  }
  function limitsAct(v, act, val, el) {
    var st = tst('limits');
    if (act === 'pin' || act === 'selpass') {
      pinPass(v, val, act === 'pin');
      var p = passOfId(v, val); if (p) { st.open = p.label; }
      tableRedraw('limits', backSel(el)); return true;
    }
    if (act === 'unpin') { S.ix.pass = null; announce('No pass pinned.'); tableRedraw('limits', '.ttools > summary, .vswitch input:checked'); ixPassChanged(); return true; }
    if (act === 'cell') { st.cell = st.cell === val ? null : val; tableRedraw('limits', backSel(el)); return true; }
    if (act === 'ltab') { S.limitsTab = val; tableRedraw('limits', '[data-act="ltab"][data-v="' + val + '"]'); return true; }
    return false;
  }
  // Escape on the card (not inside a chart's points) unpins the pass
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (e.key !== 'Escape' || !S.ix.pass || !t.closest || !t.closest('[data-table="limits"]') || (t.classList && t.classList.contains('cg-i'))) { return; }
    var v = S.summary && S.summary.setup_view;
    if (!v) { return; }
    S.ix.pass = null; announce('No pass pinned.');
    tableRedraw('limits', backSel(t.closest('[data-tc]')) || '.ttools > summary');
    ixPassChanged();
    e.preventDefault(); e.stopPropagation();
  }, true);
  // the two tabs of "Both" on a phone: the whole route first, then pass by pass
  function limitsTabs() {
    var cur = S.limitsTab === 'pass' ? 'pass' : 'route';
    return '<div class="vtabs" role="tablist" aria-label="How close each limit is">' + [['route', 'The whole route'], ['pass', 'Pass by pass']].map(function (x, i) {
      var on = x[0] === cur;
      return '<button type="button" role="tab" class="vtab' + (on ? ' on' : '') + '" id="vtab-' + x[0] + '" aria-controls="vpanel" aria-selected="' + (on ? 'true' : 'false') + '" tabindex="' + (on ? '0' : '-1') + '" data-tc="limits" data-act="ltab" data-v="' + x[0] + '">' + esc(x[1]) + '</button>';
    }).join('') + '</div>';
  }
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('vtab'))) { return; }
    if (['ArrowRight', 'ArrowLeft', 'Home', 'End'].indexOf(e.key) < 0) { return; }
    e.preventDefault();
    var next = t.getAttribute('data-v') === 'route' ? 'pass' : 'route';
    if (e.key === 'Home') { next = 'route'; } else if (e.key === 'End') { next = 'pass'; }
    S.limitsTab = next; tableRedraw('limits', '[data-act="ltab"][data-v="' + next + '"]');
  });

  // ------------------------------------------------------------------ T2: can the mill do these passes?
  // the limits grid (hand-drawn, O25) with its table controls: passes sorted by their worst
  // share, "outside only", the limits (columns) on and off, CSV
  function gridKey() { return 'limits_grid'; }
  function gridView(c) {
    var key = gridKey(), st = tst(key);
    var cols = c.columns.map(function (col, j) { return {col: col, j: j}; }).filter(function (x) { return !(ctrlOn(key, 'columns') && st.hide[x.col.id]); });
    var rows = c.rows.slice();
    if (ctrlOn(key, 'filter_status') && st.filter.outside) { rows = rows.filter(function (r) { return r.cells.some(function (x) { return x['class'] === 'outside'; }); }); }
    if (ctrlOn(key, 'sort') && st.sort === 'worst') { rows = sortBy(rows, function (r) { return r.worst_share; }); }
    var spec = {};
    Object.keys(c).forEach(function (k) { spec[k] = c[k]; });
    spec.columns = cols.map(function (x) { return x.col; });
    spec.rows = rows.map(function (r) { var o = {}; Object.keys(r).forEach(function (k) { o[k] = r[k]; }); o.cells = cols.map(function (x) { return r.cells[x.j]; }); return o; });
    return spec;
  }
  function gridBlock(c) {
    var key = gridKey(), st = tst(key), g = [];
    var typed = c.rows.some(function (r) { return r.worst_share !== undefined; });
    if (typed && ctrlOn(key, 'sort')) { g.push(tgroup('Order', tchip(key, 'sort', 'worst', st.sort === 'worst', 'Worst margin first'))); }
    var nOut = c.rows.filter(function (r) { return r.cells.some(function (x) { return x['class'] === 'outside'; }); }).length;
    if (ctrlOn(key, 'filter_status') && nOut && nOut < c.rows.length) { g.push(tgroup('Show only', tchip(key, 'filter', 'outside', !!st.filter.outside, scMark('outside') + 'passes with a value outside <span class="n">' + nOut + '</span>'))); }
    if (ctrlOn(key, 'columns') && c.columns.length > 1) {
      g.push(tgroup('Limits shown', c.columns.map(function (col) {
        return '<label class="tcheck"><input type="checkbox" data-tc="' + key + '" data-act="col" data-v="' + esc(col.id) + '"' + (st.hide[col.id] ? '' : ' checked') + '>' + esc(col.short) + '</label>';
      }).join('')));
    }
    if (typed && ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    var spec = gridView(c), bits = [];
    if (ctrlOn(key, 'filter_status') && st.filter.outside && nOut < c.rows.length) { bits.push(shownWords(spec.rows.length, c.rows.length, 'passes') || 'Passes with a value outside'); }
    if (ctrlOn(key, 'sort') && st.sort === 'worst' && typed) { bits.push('worst margin first'); }
    var hidden = c.columns.length - spec.columns.length;
    if (hidden && ctrlOn(key, 'columns')) { bits.push(hidden + ' limit' + (hidden > 1 ? 's' : '') + ' hidden'); }
    var ck = CUR_KEY;                     // the card's width key (the grid is drawn at its width)
    TBL[key] = {draw: function () { var keep = CUR_KEY; CUR_KEY = ck; try { return gridBlock(c); } finally { CUR_KEY = keep; } }, csv: function (el) { gridCsv(c, el); },
      say: function () { var sp = gridView(c); return sp.rows.length + ' passes and ' + sp.columns.length + ' limits shown.'; }};
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, bits) +
      (spec.columns.length && spec.rows.length ? chartSvg(spec) : '<p class="small soft">No pass or limit left to show.</p>') + '</div>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t.tagName !== 'INPUT' || t.type !== 'checkbox' || !t.getAttribute('data-tc')) { return; }
    tableAct(t.getAttribute('data-tc'), t.getAttribute('data-act'), t.getAttribute('data-v'), t);
  });
  var GRID_WORDS = {within: 'within', close: 'close', outside: 'outside', not_checked: 'not checked', none: 'not formed'};
  function gridCsv(c, el) {
    var spec = gridView(c), head = ['Pass', 'Worst share of the limits (fraction)'];
    spec.columns.forEach(function (col) { head.push(col.label + ': status', col.label + ': share of the limit (fraction)'); });
    var rows = spec.rows.map(function (r) {
      var line = [r.pass_id || r.label, isNum(r.worst_share) ? r.worst_share : null];
      r.cells.forEach(function (x) { line.push(GRID_WORDS[x['class']] || x['class'], isNum(x.share) ? x.share : null); });
      return line;
    });
    csvSave(gridKey(), 'mill-limits', head, rows, el);
  }

  // ------------------------------------------------------------------ T4: the tables of "Along the coil"
  // filter by friction end (the rows carry it), a fixed header, CSV of the rows shown; each row
  // names its point for the charts (data-point, package 10)
  function acTableBlock(t) {
    var base = 'along_tables', key = base + ':' + t.id, st = tst(key);
    ecRegisterRows(t);                    // package 10: its rows and its chart's points mark each other
    var typed = Array.isArray(t.items) && t.items.length === t.rows.length && Array.isArray(t.columns);
    var ends = [];
    if (typed) { t.items.forEach(function (it) { if (it.end && ends.indexOf(it.end) < 0) { ends.push(it.end); } }); }
    var endCol = typed ? t.columns.map(function (c) { return c.id; }).indexOf('end') : -1;
    var words = {};
    if (typed && endCol >= 0) { t.items.forEach(function (it, i) { if (it.end) { words[it.end] = t.rows[i][endCol]; } }); }
    var useEnd = ctrlOn(base, 'end_switch') && ends.length > 1 && ends.indexOf(st.end) >= 0 ? st.end : null;
    var idx = t.rows.map(function (r, i) { return i; }).filter(function (i) { return !useEnd || t.items[i].end === useEnd; });
    var g = [];
    if (ctrlOn(base, 'end_switch') && ends.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !useEnd, 'Both') + ends.map(function (e) { return tchip(key, 'end', e, useEnd === e, esc(words[e] || e)); }).join('')));
    }
    if (typed && ctrlOn(base, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return acTableBlock(t); }, csv: function (el) { acCsv(t, idx, el); },
      say: function () { return idx.length + ' of ' + t.rows.length + ' rows shown.'; }};
    var html = '<div class="actabw"><table class="actab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      idx.map(function (i) {
        var r = t.rows[i], it = typed ? t.items[i] : null;
        return '<tr' + (it ? ' data-point="' + esc(t.id + ':' + it.id) + '"' : '') + '>' + r.map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div>';
    if (!g.length) { return html; }
    return '<div class="tblock" data-table="' + esc(key) + '">' + toolsHtml(key, g) + activeLine(key, [useEnd ? 'Showing the rows of one friction end: ' + (words[useEnd] || useEnd) : '']) + html + '</div>';
  }
  function acCsv(t, idx, el) {
    var head = [];
    t.columns.forEach(function (c, j) { head.push(t.head[j]); if (c.unit) { head.push(t.head[j] + ' (SI)', t.head[j] + ': unit (SI)'); } });
    var rows = idx.map(function (i) {
      var line = [];
      t.columns.forEach(function (c, j) {
        var cell = t.items[i].cells[j];
        line.push(t.rows[i][j]);
        if (c.unit) { line.push(cell && isNum(cell.value) ? cell.value : null, cell ? cell.unit : ''); }
      });
      return line;
    });
    csvSave('along_tables:' + t.id, t.id, head, rows, el);
  }
  // SPEC30 package 11: the same CSV for a typed table of another key (T12)
  function acCsvAs(t, idx, el, key) {
    var head = [];
    t.columns.forEach(function (c, j) { head.push(t.head[j]); if (c.unit) { head.push(t.head[j] + ' (SI)', t.head[j] + ': unit (SI)'); } });
    csvSave(key, t.id, head, idx.map(function (i) {
      var line = [];
      t.columns.forEach(function (c, j) { var cell = t.items[i].cells[j]; line.push(t.rows[i][j]); if (c.unit) { line.push(cell && isNum(cell.value) ? cell.value : null, cell ? cell.unit : ''); } });
      return line;
    }), el);
  }

  // ------------------------------------------------------------------ T7: the proposed passes, what binds
  function bindsBlock(t) {
    var key = 'proposed_passes', st = tst(key);
    var typed = Array.isArray(t.items) && t.items.length === t.rows.length;
    if (!typed || !(ctrlOn(key, 'sort') || ctrlOn(key, 'csv'))) { return acTable(t); }
    var idx = t.rows.map(function (r, i) { return i; });
    if (ctrlOn(key, 'sort') && st.sort === 'gauge') { idx = sortBy(idx, function (i) { return t.items[i].exit_thickness_m; }); }
    if (ctrlOn(key, 'sort') && st.sort === 'reduction') { idx = sortBy(idx, function (i) { return t.items[i].reduction; }, true); }
    var natural = {gauge: 'ascending', reduction: 'descending'}, sortCol = {1: 'gauge', 2: 'reduction'};
    var g = [];
    // on a phone the column heads are hidden (one block per row): the same sort as chips
    if (ctrlOn(key, 'sort')) { g.push('<div class="tnarrow">' + tgroup('Order', tchip(key, 'sort', 'gauge', st.sort === 'gauge', 'Thinnest exit gauge first') + tchip(key, 'sort', 'reduction', st.sort === 'reduction', 'Largest reduction first')) + '</div>'); }
    if (ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return bindsBlock(t); }, csv: function (el) { bindsCsv(t, idx, el); },
      say: function () { return st.sort === 'gauge' ? 'Thinnest exit gauge first.' : st.sort === 'reduction' ? 'Largest reduction first.' : 'In the order of the passes.'; }};
    var head = t.head.map(function (x, j) { return ctrlOn(key, 'sort') && sortCol[j] ? sortTh(key, sortCol[j], x, st, natural[sortCol[j]]) : '<th scope="col">' + esc(x) + '</th>'; }).join('');
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, [st.sort === 'gauge' ? 'Thinnest exit gauge first' : st.sort === 'reduction' ? 'Largest reduction first' : '']) +
      '<div class="actabw"><table class="actab"><thead><tr>' + head + '</tr></thead><tbody>' + idx.map(function (i) {
        return '<tr data-point="' + esc((t.id || 'binds') + ':' + t.items[i].id) + '" data-pass-id="' + esc(t.items[i].pass_id || '') + '"' + (S.ix.pass && S.ix.pass === t.items[i].pass_id ? ' class="pinned"' : '') + '>' + t.rows[i].map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div></div>';
  }
  function bindsCsv(t, idx, el) {
    var head = t.head.concat(['Pass id', 'Entry gauge (m)', 'Exit gauge (m)', 'Reduction (fraction)', 'Largest reduction allowed (fraction)']);
    var rows = idx.map(function (i) {
      var it = t.items[i];
      return t.rows[i].concat([it.pass_id || '', isNum(it.entry_thickness_m) ? it.entry_thickness_m : null, isNum(it.exit_thickness_m) ? it.exit_thickness_m : null,
        isNum(it.reduction) ? it.reduction : null, isNum(it.reduction_limit) ? it.reduction_limit : null]);
    });
    csvSave('proposed_passes', 'proposed-passes', head, rows, el);
  }

  // ------------------------------------------------------------------ T3: the recipe, state by state
  function rcFrictionShorts(v) { return (v.friction_ends || []).map(function (e) { return e.end; }); }
  // a cell as the switch shows it: the first line (today, with "+N"), or the line of one friction end
  function rcLinesFor(c, end, shorts) {
    if (!end || !c.lines || c.lines.length < 2) { return null; }
    var hits = c.lines.filter(function (l) { return l.end === end; });
    var others = c.lines.filter(function (l) { return shorts.indexOf(l.end) >= 0; });
    return others.length ? hits : null;
  }
  function rcDiffers(c) {
    if (!c || !isNum(c.plant_value) || !c.values || !c.values.length) { return false; }
    return !c.values.some(function (x) { return isNum(x.value) ? x.value === c.plant_value : Array.isArray(x.range) && x.range[0] <= c.plant_value && c.plant_value <= x.range[1]; });
  }
  function rcOutside(c) { return !!c && (c.plant || []).some(function (q) { return q.kind === 'outside'; }); }
  var RC_FILTERS = [['differs', 'Mine differs'], ['outside', 'Outside the window'], ['no_model', 'No model']];
  function rcCellsOf(v, r) { return r.every_state ? [r.every_state] : v.columns.map(function (c) { return r.cells[c.id]; }).filter(Boolean); }
  function rcRowHit(v, r, f) {
    return rcCellsOf(v, r).some(function (c) { return f === 'differs' ? rcDiffers(c) : f === 'outside' ? rcOutside(c) : c.kind === 'no_model'; });
  }
  function rcState(v) {
    var key = 'recipe_states', st = tst(key), counts = {};
    RC_FILTERS.forEach(function (f) { counts[f[0]] = v.rows.filter(function (r) { return rcRowHit(v, r, f[0]); }).length; });
    var offered = RC_FILTERS.map(function (f) { return f[0]; }).filter(function (k) { return counts[k]; });
    var act = ctrlOn(key, 'filter_status') ? activeOf(st, offered) : [];
    var rows = act.length ? v.rows.filter(function (r) { return act.some(function (f) { return rcRowHit(v, r, f); }); }) : v.rows;
    var shorts = rcFrictionShorts(v), end = ctrlOn(key, 'end_switch') && shorts.indexOf(st.end) >= 0 ? st.end : null;
    var pin = ctrlOn(key, 'pin_state') && v.columns.some(function (c) { return c.id === st.pin; }) ? st.pin : null;
    return {key: key, st: st, counts: counts, offered: offered, act: act, rows: rows, end: end, shorts: shorts, pin: pin};
  }
  function rcTools(v, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'filter_status') && s.offered.length) {
      g.push(tgroup('Show only rows where', RC_FILTERS.filter(function (f) { return s.counts[f[0]]; }).map(function (f) { return tchip(key, 'filter', f[0], !!s.st.filter[f[0]], esc(f[1]) + ' <span class="n">' + s.counts[f[0]] + '</span>'); }).join('')));
    }
    if (ctrlOn(key, 'end_switch') && s.shorts.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !s.end, 'The first, with the others in the tooltip') + (v.friction_ends || []).map(function (e) { return tchip(key, 'end', e.end, s.end === e.end, esc(e.words), ' title="' + esc(e.words) + '"'); }).join('')));
    }
    if (ctrlOn(key, 'pin_state')) { g.push('<p class="small soft tnote">Pin a state: select its name.</p>'); }
    if (ctrlOn(key, 'copy')) { g.push(tgroup('Take the values', tbtn(key, 'copy', s.pin ? 'Copy the pinned state' : 'Copy for the recipe sheet'))); }
    var bits = [];
    if (s.act.length) { bits.push('Showing ' + s.rows.length + ' of ' + v.rows.length + ' rows (' + s.act.map(function (f) { return RC_FILTERS.filter(function (x) { return x[0] === f; })[0][1].toLowerCase(); }).join(' or ') + ')'); }
    if (s.end) { bits.push('values of the friction end "' + s.end + '"'); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function rcCopy(v, el) {
    var s = rcState(v), cols = s.pin ? v.columns.filter(function (c) { return c.id === s.pin; }) : v.columns;
    var lines = [v.title + ': ' + v.pass_name, ['Setting or value'].concat(cols.map(function (c) { return c.words; })).join('\t')];
    s.rows.forEach(function (r) {
      lines.push([r.name].concat(cols.map(function (c) {
        var cell = r.every_state || r.cells[c.id];
        if (!cell || cell.kind === 'blank' || cell.kind === 'na') { return ''; }
        var ls = rcLinesFor(cell, s.end, s.shorts) || cell.lines;
        return ls.map(function (l) { return (l.end ? l.end + ': ' : '') + l.text; }).join('; ');
      })).join('\t'));
    });
    copyText(lines.join('\n') + '\n', el, s.pin ? 'the pinned state' : 'the recipe, state by state');
  }

  // ------------------------------------------------------------------ T5, T6: what moves it, how far each setting can go
  function windowsState(p) {
    var key = 'windows', st = tst(key);
    var ends = [];
    p.settings.forEach(function (s) { (s.rows || []).forEach(function (r) { if (r.end && ends.indexOf(r.end) < 0) { ends.push(r.end); } }); });
    var inside = function (s) { return (s.rows || []).some(function (r) { return r.directions.some(function (d) { return d.num && (d.num.kind === 'end' || d.num.kind === 'bracket'); }); }); };
    var nIn = p.settings.filter(inside).length;
    var typedRoom = p.settings.some(function (s) { return s.num && isNum(s.num.room_share); });
    var list = p.settings.slice();
    if (ctrlOn(key, 'filter_status') && st.filter.inside && nIn) { list = list.filter(inside); }
    if (ctrlOn(key, 'sort') && st.sort === 'room' && typedRoom) { list = sortBy(list, function (s) { return s.num ? s.num.room_share : null; }); }
    var end = ctrlOn(key, 'end_switch') && ends.length > 1 && ends.indexOf(st.end) >= 0 ? st.end : null;
    return {key: key, st: st, ends: ends, nIn: nIn, typedRoom: typedRoom, list: list, end: end};
  }
  function windowsTools(sv, p, w) {
    var key = w.key, st = w.st, g = [];
    if (ctrlOn(key, 'sort') && w.typedRoom) { g.push(tgroup('Order', tchip(key, 'sort', 'room', st.sort === 'room', 'Least room first'))); }
    if (ctrlOn(key, 'filter_status') && w.nIn && w.nIn < p.settings.length) { g.push(tgroup('Show only', tchip(key, 'filter', 'inside', !!st.filter.inside, 'settings whose window ends inside the range <span class="n">' + w.nIn + '</span>'))); }
    if (ctrlOn(key, 'end_switch') && w.ends.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !w.end, 'Both') + w.ends.map(function (e) { return tchip(key, 'end', e, w.end === e, esc((sv.end_words || {})[e] || e)); }).join('')));
    }
    var bits = [];
    if (ctrlOn(key, 'filter_status') && st.filter.inside && w.nIn && w.nIn < p.settings.length) { bits.push('Showing ' + w.list.length + ' of ' + p.settings.length + ' settings (a window that ends inside the range)'); }
    if (ctrlOn(key, 'sort') && st.sort === 'room' && w.typedRoom) { bits.push('least room first'); }
    if (w.end) { bits.push('one friction end: ' + ((sv.end_words || {})[w.end] || w.end)); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function movesState(sv) {
    var key = 'moves', st = tst(key), sets = [], names = {};
    sv.moves.forEach(function (g) { g.items.forEach(function (m) { m.moved_by.forEach(function (x) { var id = x.id || x.setting; if (sets.indexOf(id) < 0) { sets.push(id); names[id] = x.setting; } }); }); });
    var pick = ctrlOn(key, 'filter_status') && sets.indexOf(st.filter.setting) >= 0 ? st.filter.setting : null;
    var typed = sv.moves.some(function (g) { return g.items.some(function (m) { return m.moved_by.some(function (x) { return x.num && isNum(x.num.change); }); }); });
    var order = ctrlOn(key, 'sort') && typed && (st.sort === 'more' || st.sort === 'less') ? st.sort : null;
    return {key: key, st: st, sets: sets, names: names, pick: pick, order: order, typed: typed};
  }
  function movesBy(m, s) {
    var list = m.moved_by;
    if (s.pick) { list = list.filter(function (x) { return (x.id || x.setting) === s.pick; }); }
    if (s.order) { list = sortBy(list, function (x) { return x.num ? x.num.change : null; }, s.order === 'more'); }
    return list;
  }
  function movesTools(sv, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'sort') && s.typed) {
      g.push(tgroup('Order', tchip(key, 'msort', 'more', s.order === 'more', 'Most room gained first') + tchip(key, 'msort', 'less', s.order === 'less', 'Most room lost first')));
    }
    if (ctrlOn(key, 'filter_status') && s.sets.length > 1) {
      g.push(tgroup('Setting', s.sets.map(function (id) { return tchip(key, 'setting', id, s.pick === id, esc(s.names[id])); }).join('')));
    }
    var bits = [];
    if (s.pick) { bits.push('Showing only ' + s.names[s.pick]); }
    if (s.order) { bits.push(s.order === 'more' ? 'most room gained first' : 'most room lost first'); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }

  // ------------------------------------------------------------------ T9, T10, T11: the cause-finding result
  var STAND_ORDER = ['CONSISTENT_LEADING', 'CONSISTENT', 'WEAKENED', 'NOT_ASSESSABLE', 'CONTRADICTED'];
  function shortlistState(sum, ids) {
    var key = 'shortlist', st = tst(key), by = {};
    sum.causes.forEach(function (c) { by[c.id] = c; });
    var list = ids.filter(function (id) { return by[id]; });
    var stands = STAND_ORDER.filter(function (s) { return list.some(function (id) { return by[id].standing === s; }); });
    var act = ctrlOn(key, 'filter_status') ? activeOf(st, stands) : [];
    if (act.length) { list = list.filter(function (id) { return act.indexOf(by[id].standing) >= 0; }); }
    var typed = list.some(function (id) { return by[id].sort; });
    var srt = ctrlOn(key, 'sort') && typed ? st.sort : null;
    if (srt === 'score') { list = sortBy(list, function (id) { return (by[id].sort || {}).score; }, true); }
    if (srt === 'standing') { list = sortBy(list, function (id) { return (by[id].sort || {}).standing; }); }
    if (srt === 'open') { list = sortBy(list, function (id) { return (by[id].sort || {}).open_questions; }, true); }
    return {key: key, st: st, by: by, ids: list, all: ids.filter(function (id) { return by[id]; }), stands: stands, act: act, srt: srt, typed: typed};
  }
  var SORT_WORDS = {score: 'highest score first', standing: 'best standing first', open: 'most open questions first'};
  function shortlistTools(sum, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'sort') && s.typed) {
      g.push(tgroup('Order', [['score', 'Score'], ['standing', 'Standing'], ['open', 'Open questions']].map(function (x) { return tchip(key, 'sort', x[0], s.srt === x[0], x[1]); }).join('')));
    }
    if (ctrlOn(key, 'filter_status') && s.stands.length > 1) {
      g.push(tgroup('Show only', s.stands.map(function (x) {
        var n = s.all.filter(function (id) { return s.by[id].standing === x; }).length;
        return tchip(key, 'filter', x, !!s.st.filter[x], '<span aria-hidden="true">' + SICON[x] + '</span> ' + esc(standingWordsOf(x)) + ' <span class="n">' + n + '</span>');
      }).join('')));
    }
    if (ctrlOn(key, 'copy')) { g.push(tgroup('Take the list', tbtn(key, 'copy', 'Copy as text'))); }
    var bits = [];
    if (s.act.length) { bits.push(shownWords(s.ids.length, s.all.length, 'causes') || 'Showing ' + s.act.map(standingWordsOf).join(' or ')); }
    if (s.srt) { bits.push(SORT_WORDS[s.srt]); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function shortlistCopy(sum, s, el) {
    var lines = ['The shortlist: ' + sum.case_name, 'A shortlist from a screening model that has not been compared with plant data, not a finding.'];
    s.ids.forEach(function (id, i) { var c = s.by[id]; lines.push((i + 1) + '. ' + c.name + (c.also_called ? ' (also called: ' + c.also_called + ')' : '') + ': ' + c.standing_words + ', score ' + c.score + (c.tie_break_words && s.srt !== 'open' ? '. ' + c.tie_break_words : '')); });
    copyText(lines.join('\n') + '\n', el, 'the shortlist');
  }
  function notesState(sum) {
    var key = 'notes', st = tst(key), ns = sum.notes_screen;
    var all = ns ? ns.shown.concat(ns.folded) : [];
    var typed = all.some(function (f) { return f.asks_for_input !== undefined; });
    var ask = ctrlOn(key, 'filter_status') && typed && st.filter.asks;
    var q = ctrlOn(key, 'search') ? st.q : '';
    var on = !!(ask || String(q || '').trim());
    var hits = all.filter(function (f) { return (!ask || f.asks_for_input) && textHit(q, [f.text, f.what_to_do || ''].concat(f.items || [])); });
    return {key: key, st: st, all: all, typed: typed, ask: ask, q: q, on: on, hits: hits, nAsk: all.filter(function (f) { return f.asks_for_input; }).length};
  }
  function notesTools(sum, s) {
    var key = s.key, g = [];
    if (!sum.notes_screen || !s.all.length) { return ''; }
    if (ctrlOn(key, 'search')) { g.push('<div class="tgrp tsearch"><label class="tlab" for="ts-' + key + '">Search the notes</label><input type="search" id="ts-' + key + '" data-tsearch="' + key + '" value="' + esc(s.st.q) + '" autocomplete="off"></div>'); }
    if (ctrlOn(key, 'filter_status') && s.typed && s.nAsk) { g.push(tgroup('Show only', tchip(key, 'filter', 'asks', !!s.st.filter.asks, 'Asks for something <span class="n">' + s.nAsk + '</span>'))); }
    return toolsHtml(key, g);
  }
  function checksState(sum, list) {
    var key = 'next_checks', st = tst(key);
    var nOpen = list.filter(function (x) { return !x.c.answered; }).length, nDone = list.length - nOpen;
    var on = ctrlOn(key, 'filter_status') && nOpen && nDone ? (st.filter.open ? 'open' : st.filter.answered ? 'answered' : null) : null;
    return {key: key, st: st, nOpen: nOpen, nDone: nDone, on: on, list: on ? list.filter(function (x) { return on === 'open' ? !x.c.answered : x.c.answered; }) : list};
  }
  function checksTools(s) {
    var key = s.key;
    if (!ctrlOn(key, 'filter_status') || !s.nOpen || !s.nDone) { return ''; }
    return toolsHtml(key, [tgroup('Show only', tchip(key, 'cfilter', 'open', s.on === 'open', 'Still open <span class="n">' + s.nOpen + '</span>') + tchip(key, 'cfilter', 'answered', s.on === 'answered', 'Answered <span class="n">' + s.nDone + '</span>'))]) +
      activeLine(key, [s.on ? 'Showing the ' + (s.on === 'open' ? 'checks still open' : 'checks answered') : '']);
  }

  // ------------------------------------------------------------------ T8: previous runs
  function runsState() {
    var key = 'runs', st = tst(key);
    var ways = [], stats = [];
    S.runs.forEach(function (r) { var w = r.way_in || 'causes'; if (ways.indexOf(w) < 0) { ways.push(w); } if (stats.indexOf(r.status) < 0) { stats.push(r.status); } });
    var fw = ctrlOn(key, 'filter_status') && ways.indexOf(st.filter.way) >= 0 ? st.filter.way : null;
    var fs = ctrlOn(key, 'filter_status') && stats.indexOf(st.filter.status) >= 0 ? st.filter.status : null;
    var q = ctrlOn(key, 'search') ? st.q : '';
    var list = S.runs.filter(function (r) {
      return (!fw || (r.way_in || 'causes') === fw) && (!fs || r.status === fs) &&
        textHit(q, [r.name || '', r.name_change || '', r.product ? productName(r.product) : '', r.product || '', isNum(r.exit_thickness_m) ? gauge(r.exit_thickness_m) : '']);
    });
    var cmp = ctrlOn(key, 'compare_two');
    // issue 95 (rank 2): a run of another kind of fault has no band shortlist to compare
    var pickable = function (r) { return r.status === 'done' && (r.way_in || 'causes') === 'causes' && !r.fault_kind; };
    st.picked = st.picked.filter(function (id) { return S.runs.some(function (r) { return r.id === id && pickable(r); }); });
    return {key: key, st: st, ways: ways, stats: stats, fw: fw, fs: fs, q: q, list: list, cmp: cmp, pickable: pickable,
      on: !!(fw || fs || String(q || '').trim())};
  }
  var WAY_WORDS = {causes: 'Cause finding', setup: 'Set-up check'};
  var STATUS_RUN_WORDS = {queued: 'waiting', running: 'running', done: 'done', failed: 'failed', cancelled: 'cancelled', interrupted: 'interrupted'};
  function runsTools(s) {
    var key = s.key, g = [];
    if (!S.runs.length) { return ''; }
    if (ctrlOn(key, 'search')) { g.push('<div class="tgrp tsearch"><label class="tlab" for="ts-runs">Search name, product or gauge</label><input type="search" id="ts-runs" data-tsearch="runs" value="' + esc(s.st.q) + '" autocomplete="off"></div>'); }
    if (ctrlOn(key, 'filter_status') && s.ways.length > 1) { g.push(tgroup('Way in', tchip(key, 'way', '', !s.fw, 'All') + s.ways.map(function (w) { return tchip(key, 'way', w, s.fw === w, esc(WAY_WORDS[w] || w)); }).join(''))); }
    if (ctrlOn(key, 'filter_status') && s.stats.length > 1) { g.push(tgroup('Status', tchip(key, 'rstatus', '', !s.fs, 'All') + s.stats.map(function (x) { return tchip(key, 'rstatus', x, s.fs === x, esc(STATUS_RUN_WORDS[x] || x)); }).join(''))); }
    if (s.cmp && S.runs.filter(s.pickable).length > 1) { g.push(tgroup('Compare', tchip(key, 'comparing', '1', !!s.st.comparing, 'Compare two runs'))); }
    return toolsHtml(key, g);
  }
  function runsBodyTop(s) {
    var bits = [];
    if (s.on) { bits.push('Showing ' + s.list.length + ' of ' + S.runs.length + ' runs'); }
    var h = activeLine(s.key, bits);
    if (s.cmp && s.st.comparing) {
      var two = s.st.picked.length === 2;
      h += '<p class="cmpbar">' + (two ? 'Two runs selected.' : 'Select two finished runs that look for a cause (' + s.st.picked.length + ' of 2).') +
        ' <button type="button" class="btn small primary" data-tc="runs" data-act="compare" data-v=""' + (two ? '' : ' disabled') + '>Compare the two</button></p>';
    }
    return h;
  }
  // the comparison of two runs: the app's own words (band_plain.compare_summaries), in a dialog
  function runsCompare(s, el) {
    if (s.st.picked.length !== 2) { return; }
    var ids = s.st.picked.slice();
    el.disabled = true;
    api('POST', '/api/compare', {runs: ids}).then(function (r) {
      el.disabled = false;
      if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The two runs could not be compared.'); return; }
      showCompare(r.data, el);
    }).catch(pageFailed);
  }
  function runById(id) { return S.runs.filter(function (r) { return r.id === id; })[0] || {name: id}; }
  function showCompare(d, back) {
    var dlg = document.createElement('dialog'), c = d.comparison, a = runById(d.runs[0]), b = runById(d.runs[1]);
    dlg.className = 'ask cmpdlg'; dlg.setAttribute('aria-labelledby', 'cmp-h');
    dlg.innerHTML = '<h2 id="cmp-h">Two runs compared</h2><p class="small">From <b>' + esc(a.name) + '</b> (' + esc(whenWords(a.created)) + ') to <b>' + esc(b.name) + '</b> (' + esc(whenWords(b.created)) + ').</p>' +
      (d.version_note ? '<p class="banner">' + esc(d.version_note) + '</p>' : '') +
      (c.line ? '<p><strong>' + esc(c.line) + '</strong></p>' : '') +
      (c.changes.length ? '<ul class="small">' + c.changes.map(function (x) {
        return '<li><strong>' + esc(x.name) + '</strong>: ' + (x.standing_before !== x.standing_after ? esc(standingWordsOf(x.standing_before)) + ', now <strong>' + esc(standingWordsOf(x.standing_after)) + '</strong>, ' : esc(standingWordsOf(x.standing_after)) + ', ') +
          'score from ' + esc(x.score_before) + ' to ' + esc(x.score_after) + ', place from ' + esc(x.rank_before) + ' to ' + esc(x.rank_after) + '</li>';
      }).join('') + '</ul>' : '<p>No cause changed its standing, place or score.</p>') +
      (c.trust ? '<p>' + esc(c.trust.replace(/\bLOW\b/g, 'low').replace(/\bMODERATE\b/g, 'moderate').replace(/\bFAIR\b/g, 'fair')) + '</p>' : '') +
      '<p class="small soft">This compares two screening results; it is not a finding. The two runs may differ in more than one answer.</p>' +
      '<div class="askbtns"><button type="button" class="btn" data-open-run="' + esc(d.runs[0]) + '">Open the older</button><button type="button" class="btn" data-open-run="' + esc(d.runs[1]) + '">Open the newer</button><button type="button" class="btn primary" data-cmp-close="1">Close</button></div>';
    document.body.appendChild(dlg);
    function close() { if (dlg.open) { dlg.close(); } dlg.remove(); if (back && back.isConnected) { back.focus({preventScroll: true}); } }
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); e.stopPropagation(); close(); });
    dlg.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } });
    dlg.addEventListener('click', function (e) { if (e.target.closest('[data-cmp-close]')) { close(); } else if (e.target.closest('[data-open-run]')) { if (dlg.open) { dlg.close(); } dlg.remove(); } });
    if (dlg.showModal) { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    var f = dlg.querySelector('[data-cmp-close]'); if (f) { f.focus(); }
    announce('Two runs compared.');
  }
  // ------------------------------------------------------------------ charts on ECharts (SPEC28 package 10)
  // One adapter and one interaction layer for every chart with axes. The view-model's chart
  // descriptions (package 8: chart_id, axes, series with their points and tips, references) are
  // the contract: ecOption turns one description into an ECharts option; nothing here computes a
  // physical quantity or rewords a tip (R4). The vendored library (/vendor/echarts.min.js, loaded
  // before app.js) is used only through this file. A chart is one Tab stop: the arrow keys go
  // from point to point and the read-out beside it says what the tooltip says. Series on and off,
  // the pinned pass, zoom in time and export are the layer's own buttons, each drawn only where
  // band_plain.RESULT_CONTROLS lists it for the chart's family (A5).
  S.ix.hidden = {};                       // chart id -> {series id: true} (kept over redraws)
  S.ix.zoom = {};                         // chart id -> {from, to} in the x axis' unit, or none
  var EC = {box: {}, reg: {}, io: null, rows: {}, dark: null};
  // the page's font (no quotes: the exported SVG carries it in an attribute)
  var EC_FONT = 'system-ui,-apple-system,Segoe UI,Roboto,Helvetica Neue,Arial,sans-serif';
  var EC_TOKEN = {blue: '--blue', orange: '--orange', purple: '--purple', neutral: '--soft', ink: '--ink', soft: '--soft',
    more: '--more', less: '--less', free: '--free', 'ac-line': '--ac-line', out: '--out', red: '--red'};
  var EC_MISSING = 'Charts could not be drawn: the chart library is missing. Reinstall the app.';
  var EC_KEYS = 'The arrow keys go from point to point, Up and Down from line to line; Escape leaves.';
  // the card types drawn here (the others keep their drawing until their step of package 10)
  var EC_CARD_TYPES = ['bars', 'pass_levels', 'records', 'route_friction', 'cycle', 'shares', 'loads', 'zones', 'width_lines', 'width_band',
    'step_response', 'valve_map', 'range'];
  var EC_WIDTH_TYPES = ['zones', 'width_lines', 'width_band'];
  function ecLib() { return window.echarts && typeof window.echarts.init === 'function' ? window.echarts : null; }
  function ecCardMoved(c) { return !!c && EC_CARD_TYPES.indexOf(c.type) >= 0; }
  // a chart control is drawn only where its row of RESULT_CONTROLS names the chart's family
  function ecCtl(fam, id) {
    var list = (M && M.result_controls) || [];
    for (var i = 0; i < list.length; i++) { if (list[i].id === id) { return (list[i].charts || []).indexOf(fam) >= 0; } }
    return false;
  }
  // a result stored before package 8 carries no chart descriptions: its charts are in the report
  function ecNoChart() { return '<p class="small soft ecnochart">This chart is not drawn for a result stored by an earlier version of the app; the full report has it.</p>'; }

  // ------------------------------------------------------------------ colours, from the page's own variables
  function ecVar(n) { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
  function ecTheme() {
    var T = {ink: ecVar('--ink'), soft: ecVar('--soft'), line: ecVar('--line'), card: ecVar('--card'), paper: ecVar('--paper'), strip: ecVar('--strip'),
      panel: ecVar('--panel'), pinBg: ecVar('--cl-bg'), pin: ecVar('--cl'), focus: ecVar('--focus'), tok: {}};
    Object.keys(EC_TOKEN).forEach(function (k) { T.tok[k] = ecVar(EC_TOKEN[k]) || T.ink; });
    return T;
  }
  function ecCol(T, token) { return T.tok[token] || T.tok.blue; }
  function ecDash(d) { return d === 'dashed' ? [7, 4] : d === 'dotted' ? [2, 3] : 'solid'; }
  function ecSym(shape) { return shape === 'square' ? 'rect' : shape === 'diamond' ? 'diamond' : 'circle'; }
  function ecPath(o, p) { (p || []).forEach(function (k) { o = o === null || o === undefined ? undefined : o[k]; }); return o; }
  // the points of a series: its own, or the chart's list it names (points_from)
  function ecPts(box, ser) { return ser.points || ecPath(box.desc, ser.points_from) || []; }
  // the dense line of a series as [x, y] pairs (no marks of its own), or null
  function ecDense(box, ser) {
    if (Array.isArray(ser.line)) { return ser.line; }
    var lf = ser.line_from;
    if (!lf) { return null; }
    if (lf.points) { return (ecPath(box.desc, lf.points) || []).map(function (q) { return [q.x, q.y]; }); }
    var root = box.o.src || box.desc, xs = ecPath(root, lf.x) || [], ys = ecPath(root, lf.y) || [];
    return xs.map(function (x, i) { return [x, ys[i]]; });
  }
  // an axis title with its unit, as today's charts write it (a title that names its unit already
  // keeps its words)
  function ecAxisWords(a) {
    if (!a) { return ''; }
    var u = a.unit_label || a.unit || '', t = a.title || '';
    var named = u && new RegExp('(^|[\\s,(])' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([\\s,;)]|$)').test(t);
    return t + (u && !named ? ', ' + u : !u && a.dimensionless ? ' (no unit)' : '');
  }
  function ecPassCode(pid) { return pid && /^[A-Z]{1,4}\d{1,2}$/.test(pid) ? pid : ''; }
  function ecTextAlt(box) {
    var d = box.desc, ta = d.text_alternative || {}, out = [];
    if (ta.from_points) { d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.tip) { out.push(q.tip); } }); }); }
    // the phases of a time chart, each in its own words (a name the drawing has no room for is
    // still here)
    var phases = d.x_kind === 'time' ? (d.phases || []).filter(function (ph) { return ph.tip; }).map(function (ph) { return ph.tip; }) : [];
    return {lead: ta.lead || '', items: out.concat(ta.lines || []).concat(phases)};
  }

  // ------------------------------------------------------------------ the box a render writes
  // o: {fam (RESULT_CHARTS id), src (the card's chart, for line_from paths), list (false: the
  // card has its own "chart as a list"), group (charts that share a read-out), extra (html under
  // the chart), pass (a chart with passes: it marks the pinned pass)}
  function ecHeight(box, w) {
    var d = box.desc, narrow = w < 600, k = box.o.shape;
    if (k === 'multiples') { var cols = w >= 900 ? 4 : w >= 520 ? 2 : 1; return Math.ceil(d.length / cols) * 250; }
    if (k === 'rows') { return ecRowsOf(box).length * (narrow ? 44 : 36) + ecRowsTop(box) + 32 + 16 * ecTitleLines(box.desc.x_axis, w).length; }
    return ({timeline: narrow ? 250 : 262, crown: narrow ? 390 : 400, tail: narrow ? 290 : 300, recipe: narrow ? 300 : 340,
      temperature: narrow ? 290 : 300, between: narrow ? 280 : 300, loads: 170, cycle: narrow ? 280 : 290, width: narrow ? 250 : 270, step: narrow ? 280 : 290,
      valves: ecValvesHeight(box, w)})[k] || 300;
  }
  // an axis title as lines that fit the chart box (a number and its unit never apart)
  function ecTitleLines(a, w) {
    var t = ecAxisWords(a).replace(/(\d) (?=[^\s\d])/g, '$1\u00a0');
    return t ? wrapLines(t, Math.max(120, w - 24), 12) : [];
  }
  // the room above the rows of a row chart: for the name of a shaded range above it
  function ecRowsTop(box) { return (box.desc.references || []).some(function (r) { return (isNum(r.from) || isNum(r.value)) && (r.label || ''); }) ? 26 : 12; }
  function ecKeyNotes(box) {
    var ds = box.o.shape === 'multiples' ? box.desc : [box.desc], seen = {}, out = [];
    ds.forEach(function (d) { (d.key_notes || []).forEach(function (k) { if (!seen[k.id]) { seen[k.id] = true; out.push(k); } }); });
    // the band between two lines (width band): its words as a key line, the band as its swatch
    ds.forEach(function (d) { (d.references || []).forEach(function (r) { if (r.between && r.tip) { out.push({id: r.id, words: r.tip, mark: {shape: 'band'}}); } }); });
    if (!out.length) { return ''; }
    return '<ul class="eckey eknotes">' + out.map(function (k) {
      var g = k.mark && k.mark.shape === 'band' ? '<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><rect x=".5" y="3.5" width="13" height="7" fill="var(--panel)" stroke="var(--soft)"/></svg>' : k.mark && k.mark.shape === 'hatch' ? '<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><rect x=".5" y=".5" width="13" height="13" fill="var(--card)" stroke="var(--soft)"/><path d="M0 14 14 0M-4 10 10-4M4 18 18 4" stroke="var(--soft)" stroke-width="1.6"/></svg>' : ecKeyGlyph(k.mark || {shape: 'line'});
      return '<li>' + g + esc(k.words) + '</li>';
    }).join('') + '</ul>';
  }
  function ecW0() { return Math.max(280, Math.min(1112, drawW0())); }
  function ecBox(desc, o) {
    var id = o.id || desc.chart_id, box = {id: id, desc: desc, o: o};
    EC.box[id] = box;
    var lib = ecLib();
    var list = o.list === false ? '' : ecListFold(box, !lib);
    if (!lib) { return '<figure class="ecfig ecnone" data-ecfig="' + esc(id) + '">' + (o.extra || '') + list + '</figure>'; }
    var h = ecHeight(box, ecW0()), fam = o.fam;
    var bar = ecSeriesBar(box) + ecZoomBar(box) + (o.pass && ecCtl(fam, 'pin_pass') ? '<p class="ecpin" data-ec-pin="' + esc(id) + '">' + ecPinLine(box) + '</p>' : '');
    // print: paper cannot zoom, so a time chart with presets prints the whole coil and each
    // preset window as charts of their own, each with its heading (as today's three panels)
    var pre = o.fixedZoom || desc.x_kind !== 'time' ? [] : ecPresets(box), print = '';
    if (pre.length) {
      print = '<div class="ecprint printonly">' + pre.map(function (p) {
        var pid = id + '~' + p.id;
        EC.box[pid] = {id: pid, desc: desc, o: dictWith(o, {id: pid, fixedZoom: {from: p.from, to: p.to}, group: null, printOnly: true})};
        return '<p class="acbt">' + esc(p.label) + '</p><div class="ecchart" data-chart-id="' + esc(pid) + '" role="img" aria-label="' + esc((o.label || desc.description || '') + ' ' + p.label) + '" style="height:' + h + 'px"></div>';
      }).join('') + '</div>';
    }
    var label = o.label || desc.description || '';
    var saves = [['export_png', 'png', 'Picture (PNG)'], ['export_svg', 'svg', 'Drawing (SVG)'], ['export_csv', 'csv', 'Points (CSV)']].filter(function (x) { return ecCtl(fam, x[0]); });
    return '<figure class="ecfig' + (o.shape === 'width' ? ' ecw' : '') + '" data-ecfig="' + esc(id) + '">' + (bar ? '<div class="ecbar noprint">' + bar + '</div>' : '') +
      (pre.length ? '<p class="acbt printonly">' + esc('The whole coil' + (desc.total_words ? ': ' + desc.total_words : '')) + '</p>' : '') +
      '<div class="ecchart" data-chart-id="' + esc(id) + '" tabindex="0" role="img" aria-label="' + esc(label) + '" aria-describedby="eck-' + esc(id) + '" style="height:' + h + 'px"></div>' +
      '<span class="sr" id="eck-' + esc(id) + '">' + EC_KEYS + '</span>' +
      ecKeyNotes(box) + (ecCtl(fam, 'readout') ? '<p class="ecread noprint" id="ecr-' + esc(id) + '" aria-live="polite"></p>' : '') + (o.extra || '') + print +
      (saves.length ? '<details class="ectools noprint"><summary>Save this chart</summary><div class="ecsaves">' + saves.map(function (x) {
        return '<button type="button" class="btn small" data-ec="save" data-ec-id="' + esc(id) + '" data-ec-v="' + x[1] + '">' + x[2] + '</button>';
      }).join('') + '</div></details>' : '') + list + '</figure>';
  }
  function ecListFold(box, open) {
    var ta = ecTextAlt(box);
    return '<details class="more eclist"' + (open ? ' open' : '') + ' data-eclist="' + esc(box.id) + '"><summary>The chart as a list</summary>' +
      (ta.lead ? '<p class="small">' + esc(ta.lead) + '</p>' : '') + '<ul class="small">' + ta.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  // the key of a chart: the layer's buttons (series on and off) or, where that control is not
  // listed, the same marks as a plain key
  function ecKeyGlyph(m, T) {
    var col = 'var(' + (EC_TOKEN[m.colour] || '--blue') + ')', dash = m.dash === 'dashed' ? ' stroke-dasharray="6 3"' : m.dash === 'dotted' ? ' stroke-dasharray="2 3"' : '';
    var open = m.fill === 'open', fill = open ? 'var(--card)' : col;
    var mk = m.shape === 'square' ? '<rect x="9" y="1" width="8" height="8" fill="' + fill + '" stroke="' + col + '"/>' : m.shape === 'diamond' ? '<path d="M13 0 18 5 13 10 8 5Z" fill="' + fill + '" stroke="' + col + '"/>' :
      m.shape === 'bar' ? '<rect x="6" y="1" width="14" height="8" fill="' + fill + '" stroke="' + col + '"/>' : m.shape === 'line' ? '' : '<circle cx="13" cy="5" r="4" fill="' + fill + '" stroke="' + col + '"/>';
    var line = m.shape === 'bar' || m.noline ? '' : '<line x1="1" y1="5" x2="25" y2="5" stroke="' + col + '" stroke-width="2"' + dash + '/>';
    return '<svg viewBox="0 0 26 10" width="26" height="10" aria-hidden="true">' + line + mk + '</svg>';
  }
  function ecKeyItems(box) {
    var d = box.desc;
    if (box.o.shape === 'multiples' || box.o.shape === 'timeline') { return []; }
    // a series that goes on and off with another (a linear estimate with its response) has no
    // button of its own
    return d.series.filter(function (s) { return !s.toggle_with && (ecPts(box, s).length || ecDense(box, s)); }).map(function (s) {
      var m = s.mark || {};
      return {id: s.id, label: s.label, mark: dictWith(m, {noline: m.shape !== 'line' && (box.o.shape === 'rows' || box.o.shape === 'loads' || !!s.bars)})};
    });
  }
  function dictWith(a, b) { var o = {}; Object.keys(a).forEach(function (k) { o[k] = a[k]; }); Object.keys(b).forEach(function (k) { o[k] = b[k]; }); return o; }
  function ecSeriesBar(box) {
    var items = ecKeyItems(box), refs = box.o.refKey ? (box.desc.references || []).filter(function (r) { return r.label && isNum(r.value); }) : [];
    var refKey = refs.map(function (r) { return '<li>' + ecKeyGlyph({shape: 'line', dash: r.dash || 'dashed', colour: r.colour || 'neutral'}) + esc(r.values && r.values.length > 1 && r.tip ? r.tip : r.label) + '</li>'; }).join('');
    if (items.length < 2) { return refKey ? '<ul class="eckey">' + refKey + '</ul>' : ''; }
    var hid = S.ix.hidden[box.id] || {};
    if (!ecCtl(box.o.fam, 'series_toggle')) {
      return '<ul class="eckey">' + items.map(function (k) { return '<li>' + ecKeyGlyph(k.mark) + esc(k.label) + '</li>'; }).join('') + refKey + '</ul>';
    }
    return '<div class="ecsers" role="group" aria-label="Lines shown">' + items.map(function (k) {
      var on = !hid[k.id];
      return '<button type="button" class="ecser' + (on ? '' : ' off') + '" data-ec="ser" data-ec-id="' + esc(box.id) + '" data-ec-v="' + esc(k.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + ecKeyGlyph(k.mark) + esc(k.label) + '</button>';
    }).join('') + '</div>' + (refKey ? '<ul class="eckey">' + refKey + '</ul>' : '');
  }
  // zoom in time: the buttons, and the presets of the description (today's magnified start and
  // end); a chart of crown and bending finds its crowded start and end as today's chart did
  function ecPresets(box) {
    return box.desc.zoom_presets || [];
  }
  function ecZoomBar(box) {
    if (box.desc.x_kind !== 'time' || !ecCtl(box.o.fam, 'zoom')) { return ''; }
    var z = S.ix.zoom[box.id], b = function (v, label, on, title) {
      return '<button type="button" class="ecz' + (on ? ' on' : '') + '" data-ec="zoom" data-ec-id="' + esc(box.id) + '" data-ec-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (title ? ' title="' + esc(title) + '"' : '') + '>' + esc(label) + '</button>';
    };
    var pre = ecPresets(box).map(function (p) { return b('preset:' + p.id, p.id === 'start' ? 'Start' : p.id === 'end' ? 'End' : p.label, !!z && z.preset === p.id, p.label); }).join('');
    return '<div class="eczoom" role="group" aria-label="Zoom in time">' + b('in', 'Zoom in', false) + b('out', 'Zoom out', false) + b('all', box.o.whole || 'Whole coil', !z) + pre + '</div>' +
      (box.desc.zoom_hint ? '<p class="small soft ezhint">' + esc(box.desc.zoom_hint) + '</p>' : '');
  }
  function ecPinLine(box) {
    var pid = S.ix.pass;
    if (!pid || !ecHasPass(box, pid)) { return ''; }
    return 'Pinned: <b>' + esc(ecPassName(box, pid)) + '</b> <button type="button" class="btn link" data-ec="unpin" data-ec-id="' + esc(box.id) + '">Unpin</button>';
  }
  function ecHasPass(box, pid) {
    var d = box.o.shape === 'multiples' ? box.desc[0] : box.desc;
    return !!d && d.series.some(function (s) { return ecPts(box, s).some(function (q) { return q.pass_id === pid; }); }) ||
      !!(d && d.x_axis && Array.isArray(d.x_axis.categories) && d.x_axis.categories.some(function (c) { return c.pass_id === pid; }));
  }
  function ecPassName(box, pid) {
    var v = S.summary && S.summary.setup_view, p = v && v.passes ? passOfId(v, pid) : null;
    if (p) { return p.pass_name || p.short || pid; }
    var d = box.o.shape === 'multiples' ? box.desc[0] : box.desc, cat = d && d.x_axis && Array.isArray(d.x_axis.categories) ? d.x_axis.categories.filter(function (c) { return c.pass_id === pid; })[0] : null;
    return cat ? (ecPassCode(pid) ? pid + ', ' : '') + cat.label + ' µm' : pid;
  }

  // ------------------------------------------------------------------ the option
  // ctx: {T (colours), w (px), h (px)}; returns {option, sers: the points a person can reach,
  // per drawn series: [{sid, label, eIdx, items: [{x, y, tip, pid, di}]}]}
  function ecRowsOf(box) {
    var rows = [], d = box.desc;
    d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (typeof q.y === 'string' && rows.indexOf(q.y) < 0) { rows.push(q.y); } }); });
    ((box.o.src || {}).rows || []).forEach(function (r) { if (r.label && rows.indexOf(r.label) < 0) { rows.push(r.label); } });
    return rows;
  }
  function ecAxisBase(T, narrow) {
    return {axisLine: {lineStyle: {color: T.soft}}, axisTick: {lineStyle: {color: T.soft}}, axisLabel: {color: T.soft, fontSize: 12, hideOverlap: true, formatter: ecTick},
      splitLine: {lineStyle: {color: T.line, opacity: 0.7}}, nameTextStyle: {color: T.ink, fontSize: 12}, splitNumber: narrow ? 3 : 5};
  }
  // the numbers of an axis: three significant figures, as today's charts write them
  function ecTick(v) { return sig(v, 3); }
  function ecTip(T) {
    return {trigger: 'item', confine: true, enterable: false, transitionDuration: 0, backgroundColor: T.card, borderColor: T.soft, borderWidth: 1,
      padding: [6, 9], textStyle: {color: T.ink, fontSize: 13, fontFamily: EC_FONT}, extraCssText: 'max-width:320px;white-space:normal;box-shadow:0 2px 6px rgba(0,0,0,.18);border-radius:6px'};
  }
  function ecOption(box, ctx) {
    if (box.o.shape === 'multiples') { return ecMultiples(box, ctx); }
    if (box.o.shape === 'loads') { return ecLoads(box, ctx); }
    if (box.o.shape === 'valves') { return ecValves(box, ctx); }
    var d = box.desc, T = ctx.T, W = ctx.w, H = ctx.h, narrow = W < 600, shape = box.o.shape, hid = S.ix.hidden[box.id] || {};
    var xa = d.x_axis || {}, ya = d.y_axis || d.y_axis_desc || null;
    var xCat = Array.isArray(xa.categories), yCat = !!(ya && ya.categories === true), rows = yCat ? ecRowsOf(box) : [];
    var ends = !narrow && d.series.some(function (s) { return s.end_label && !hid[s.id]; });
    var y2 = d.y2_axis || null, two = shape === 'crown' && !!y2;   // crown: a small panel below
    var y2R = y2 && !two;
    var grid = {left: yCat ? 8 : 58, right: ends ? (y2R ? 196 : 150) : y2R ? 54 : 22, top: shape === 'timeline' || shape === 'crown' ? 62 : yCat ? ecRowsTop(box) : 40, bottom: 56, containLabel: yCat};
    var CROWN_H = 64, CROWN_GAP = 34;
    if (two) { grid.bottom += CROWN_H + CROWN_GAP; }
    // a width chart: its plot is the barrel at the strip drawing's own pixels (both strip edges at
    // the same x as on the drawing above), its y numbers inside the plot
    var wid = shape === 'width';
    if (wid) {
      var sg = ctx.strip || {left: Math.round(W * ML / 1000), right: Math.round(W * MR / 1000)};
      // (a plot cannot start left of its box: where the barrel's end lies outside the box, the
      // plot starts at the box's edge and its axis at the mm the drawing has there)
      grid.left = Math.max(0, sg.left); grid.right = Math.max(0, sg.right); grid.top = 40;
      if (ctx.strip) { box.o.xmin = (grid.left - sg.a) / sg.b; box.o.xmax = (W - grid.right - sg.a) / sg.b; }
    }
    if (shape === 'step' && ends) { grid.right = 150; }
    if (shape === 'step' && (d.references || []).length) { grid.top = 58; }
    var plotW = Math.max(60, W - grid.left - grid.right - (yCat ? Math.min(200, W * 0.4) : 0)), plotH = Math.max(40, H - grid.top - grid.bottom);
    var src0 = box.o.src || {};
    var cats = xCat ? xa.categories.map(function (c) { var code = ecPassCode(c.pass_id); return (code ? code + '\n' : '') + c.label; }) : null;
    var catIdx = function (q) { if (!xCat) { return q.x; } for (var i = 0; i < xa.categories.length; i++) { if (xa.categories[i].pass_id === (q.pass_id || q.x)) { return i; } } return null; };
    var mag = !!xa.magnitude, clip = !!xa.clip;
    var xv = function (q) { var x = xCat ? catIdx(q) : q.x; if (mag && isNum(x)) { x = Math.abs(x); } if (clip && isNum(x)) { x = Math.max(xa.min, Math.min(xa.max, x)); } return x; };
    var yv = function (q) { return yCat ? q.y : isNum(q.y) ? q.y : null; };
    var series = [], sers = [], frame = {type: 'line', id: 'ecframe', data: [], silent: false, symbol: 'none', z: 1, markLine: {symbol: 'none', silent: false, data: []}, markArea: {silent: false, data: []}};
    series.push(frame);
    // the y range (value axes): the description's where it has one, else the drawn values
    var ys = [];
    var ylo = ya && isNum(ya.min) ? ya.min : null, yhi = ya && isNum(ya.max) ? ya.max : null;
    var xlo = isNum(xa.min) ? xa.min : null, xhi = isNum(xa.max) ? xa.max : null;
    var endLabs = [], wlNames = [];
    // the proposed passes: room below the last gauge for its step's words
    if (shape === 'recipe' && isNum(ylo)) { ylo = ylo / 1.5; }
    var logPy = function (v) { return grid.top + plotH * (1 - (Math.log(v) - Math.log(ylo)) / ((Math.log(yhi) - Math.log(ylo)) || 1)); };
    d.series.forEach(function (s, k) {
      var pts = ecPts(box, s), dense = ecDense(box, s), m = s.mark || {}, col = ecCol(T, m.colour), open = m.fill === 'open';
      pts.forEach(function (q) { if (isNum(q.y)) { ys.push(q.y); } });
      (dense || []).forEach(function (p) { if (isNum(p[1])) { ys.push(p[1]); } });
      if (hid[s.id] || (s.toggle_with && hid[s.toggle_with])) { return; }
      var yIdx = s.y_axis === 'y2' && y2 ? 1 : 0, items = [];
      var data = pts.map(function (q, i) {
        var it = {x: q.x, y: q.y, tip: q.tip || '', pid: q.pass_id || null, di: i};
        if (q.tip && (yCat ? typeof q.y === 'string' : shape === 'loads' || isNum(q.y) || s.bars === 'spans')) { items.push(it); }
        return {value: [xv(q), yv(q)], tip: q.tip || '', pid: q.pass_id || null};
      });
      // marks of today's size: 8 px on the lines, 11 px where a mark stands alone (row charts)
      var sym = {symbol: ecSym(m.shape), symbolSize: shape === 'rows' ? 11 : 8, itemStyle: {color: open ? T.card : col, borderColor: open ? col : T.card, borderWidth: open ? 2 : 1}};
      var base = {id: 's:' + s.id, name: s.label, xAxisIndex: 0, yAxisIndex: yIdx, z: 3, emphasis: {scale: 1.6, focus: 'none'}};
      var ser = null, extra = [];
      if (s.bars === 'spans') {
        // the zones of a flatness roll: a bar from 0 to its reading across the zone's width; a
        // zone that does not cover the strip, a thin outline at 0 (the fifth value says so)
        ser = dictWith(base, {type: 'custom', encode: {x: [0, 2], y: 1}, data: pts.map(function (q, i) {
          return {value: [q.x, isNum(q.y) ? q.y : 0, q.x2, i, isNum(q.y) ? 0 : 1], tip: q.tip || '', pid: null};
        }), renderItem: ecZoneItem(col, open, T)});
      } else if (s.bars === 'from_axis') {
        // a bar's value above it; above the limit line where that line runs there (today's
        // chart puts it inside the bar's top; a label inside a bar is drawn under the bars here)
        var lim = !yCat ? (d.references || []).filter(function (r) { return isNum(r.value); })[0] : null;
        if (lim && isNum(ya.max)) {
          var py = function (v) { return H - 56 - (H - 56 - 40) * (v - (ya.min || 0)) / ((ya.max - (ya.min || 0)) || 1); };
          data.forEach(function (o) { var v = o.value[1]; if (isNum(v) && Math.abs(py(v) - 9 - py(lim.value)) < 16) { o.label = {offset: [0, Math.min(0, py(lim.value) - py(v) - 4)]}; } });
        }
        ser = dictWith(base, {type: 'bar', data: data, barGap: '-100%', barMaxWidth: yCat ? 18 : 60, barCategoryGap: '30%', itemStyle: {color: col},
          label: {show: true, position: yCat ? 'right' : 'top', color: T.ink, fontSize: 12, formatter: function (p) { return ecBarLabel(p.value, ya, xa, yCat, narrow); }}});
      } else if (pts.some(function (q) { return isNum(q.x2); })) {
        // a span per row (the ends a flow stress allows, the roll-contact range, a possible range)
        var off = shape === 'rows' && s.id === 'contact' ? 6 : s.id === 'ends' ? -5 : 0;
        var spanKind = s.id === 'contact' ? 'bar' : s.id === 'range' ? (open ? 'rangeopen' : 'range') : 'line';
        // (the fifth value: the span's offset from its row's middle, in pixels)
        ser = dictWith(base, {type: 'custom', data: pts.map(function (q, i) { return {value: [q.x, q.y, q.x2, i, off], tip: q.tip || '', pid: q.pass_id || null}; }), encode: {x: [0, 2], y: 1},
          renderItem: ecSpanItem(col, spanKind, off, T), z: s.id === 'range' ? 2 : 3});
      } else if (dense) {
        // a line drawn through many values (no marks of its own) and its marked points on it
        ser = dictWith(base, {type: 'line', data: dense.map(function (p) { return [p[0], p[1]]; }), symbol: 'none', silent: true, z: 2,
          lineStyle: {color: col, width: 2, type: ecDash(m.dash)}, connectNulls: false, step: s.step ? 'end' : false});
        if (pts.length) {
          var dots = dictWith(dictWith(base, {id: 's:' + s.id + ':pts', type: 'scatter', data: data}), sym);
          if (src0.type === 'width_lines') {
            // the line's name beside its marked point (today's chart names its lines there)
            // (placed once the y range is known: clear of every line and of the other names)
            wlNames.push({dots: dots, q: pts[0], text: s.label, col: col});
          }
          if (src0.type === 'width_band') {
            dots.data = data.map(function (o, i) { var f = pts[i].fill; return dictWith(o, {itemStyle: {color: f === 'open' ? T.card : col, borderColor: col, borderWidth: 2}}); });
          }
          extra.push(dots);
          if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: dense.length ? dense[dense.length - 1][1] : null, yIdx: yIdx}); }
        } else if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: dense.length ? dense[dense.length - 1][1] : null, yIdx: yIdx}); }
      } else if (yCat || shape === 'loads' || box.desc.kind === 'card') {
        var offs = s.id === 'used' && shape === 'rows' && ((box.o.src || {}).rows || []).some(function (r) { return r.contact; }) ? -5 : 0;
        if (pts.some(function (q) { return isNum(q.x_lo); })) {
          // the measuring-error ranges of the records, on the same offsets as their marks
          extra.push(dictWith(base, {id: 's:' + s.id + ':err', type: 'custom', silent: true, z: 2, data: pts.map(function (q, i) { return {value: [q.x_lo, q.y, q.x_hi, i]}; }).filter(function (o) { return isNum(o.value[0]); }),
            encode: {x: [0, 2], y: 1}, renderItem: ecSpanItem(col, 'thin', ecRecOff(box, s.id))}));
        }
        ser = dictWith(dictWith(base, {type: 'scatter', data: data.map(function (o, i) { var q = pts[i], r = ecRecOff(box, s.id, q); if (r || offs) { o.symbolOffset = [0, r + offs]; } if (shape === 'loads') { o.value = [o.value[0], 0]; } return o; })}), sym);
      } else {
        // a line through its points (the time charts, the tail, the proposed passes, the pass views)
        ser = dictWith(dictWith(base, {type: 'line', data: data, connectNulls: false, step: s.step ? 'end' : false, lineStyle: {color: col, width: 2.2, type: ecDash(m.dash)}}), sym);
        var lastq = pts.filter(function (q) { return isNum(q.y); }).pop();
        if (shape === 'recipe' && m.dash && m.dash !== 'solid') {
          // a band of the card's colour under a dashed line: a grid line never shows through its
          // gaps (it read as a second, pale line where a step lies on a grid line)
          extra.push({type: 'line', id: 'aux:halo:' + s.id, silent: true, symbol: 'none', z: 2, step: s.step ? 'end' : false, tooltip: {show: false},
            data: data.map(function (o) { return o.value; }), lineStyle: {color: T.card, width: 5, type: 'solid'}});
        }
        if (shape === 'recipe' && lastq) {
          // the line runs on a little past its last step, as today's chart draws it (no point there)
          var run = {type: 'line', id: 'aux:' + s.id, silent: true, symbol: 'none', z: 2, data: [[lastq.x, lastq.y], [lastq.x + 0.45, lastq.y]], lineStyle: {color: col, width: 2.2, type: ecDash(m.dash)}, tooltip: {show: false}};
          extra.push(run);
          if (s.end_label && ends) { endLabs.push({ser: run, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: lastq.y, yIdx: yIdx, past: (box.o.xmax !== undefined ? 0 : (xhi - lastq.x - 0.45)) }); }
        } else if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: lastq ? lastq.y : null, yIdx: yIdx}); }
        if (shape === 'recipe' && s.id === 'proposal' && box.o.stepLabels) {
          // the words broken into lines here (never by ECharts), so the height the layer places is
          // the height drawn: one line where it fits before the next step, else lines that fit
          var stepLines = function (t) { return t.length * 6.1 <= box.o.stepLabels ? [t] : wrapLines(t, box.o.stepLabels, 11); };
          ser.label = {show: true, position: 'right', distance: 6, offset: [0, 14], color: T.soft, fontSize: 11, align: 'left', lineHeight: 13,
            formatter: function (p) { var q = pts[p.dataIndex]; return q && q.x > 0 && q.step_label ? stepLines(q.step_label).join('\n') : ''; }};
          // each step's words below its step, or above it where "your passes" runs below; never
          // across a line or the axis
          var plant = (d.series.filter(function (x) { return x.id !== s.id; })[0] || {}).points || [];
          data.forEach(function (o, i) {
            var q = pts[i];
            if (!q || !(q.x > 0) || !q.step_label || !isNum(q.y)) { return; }
            var hh = stepLines(q.step_label).length * 13, y0 = logPy(q.y);
            var other = plant.filter(function (r) { return isNum(r.y) && r.x <= q.x; }).pop(), oy = other ? logPy(other.y) : null;
            var hits = function (a, b) { return oy !== null && oy >= a - 4 && oy <= b + 4; };
            var below = [y0 + 6, y0 + 6 + hh], above = [y0 - 6 - hh, y0 - 6];
            var up = (hits(below[0], below[1]) || below[1] > grid.top + plotH - 2) && !hits(above[0], above[1]) && above[0] > grid.top;
            o.label = {offset: [0, up ? -(6 + hh / 2) : 6 + hh / 2]};
          });
        }
      }
      ser.__sid = s.id;
      series.push(ser);
      var eIdx = series.length - 1;
      extra.forEach(function (e) { series.push(e); if (e.type === 'scatter' && String(e.id).indexOf(':pts') > 0) { eIdx = series.length - 1; } });
      sers.push({sid: s.id, label: s.label, eIdx: eIdx, items: items, pass: items.some(function (it) { return it.pid; })});
    });
    if (yCat) { ylo = null; yhi = null; }
    if (!yCat && ylo === null && ys.length) {
      var lo = Math.min.apply(null, ys.concat([0])), hi = Math.max.apply(null, ys.concat([0]));
      (d.references || []).forEach(function (r) { if (isNum(r.value)) { lo = Math.min(lo, r.value); hi = Math.max(hi, r.value); } });
      ylo = lo; yhi = hi > lo ? hi + (hi - lo) * 0.12 : lo + 1;
      if (shape === 'cycle' || src0.type === 'width_band') {   // its own range, 8 % room each way (today's)
        lo = Math.min.apply(null, ys); hi = Math.max.apply(null, ys);
        var pad = ((hi - lo) || 2) * 0.08; ylo = lo - pad; yhi = hi + pad;
      }
    }
    // the axes
    var A = ecAxisBase(T, narrow);
    var xAxis = dictWith(A, {type: xCat ? 'category' : xa.log ? 'log' : 'value', name: ecAxisWords(xa), nameLocation: 'middle', nameGap: xCat ? 44 : 30,
      min: xCat ? null : (box.o.xmin !== undefined ? box.o.xmin : xlo), max: xCat ? null : (box.o.xmax !== undefined ? box.o.xmax : xhi),
      axisPointer: {show: !!box.o.group, type: 'line', triggerTooltip: false, label: {show: false}, lineStyle: {color: T.soft, type: [4, 3]}}});
    // the x title: on a row chart across the whole chart box (centred on the box, not on the
    // plot beside the row names); a number and its unit never on two lines
    if (yCat) {
      var lw = Math.min(narrow ? 120 : 200, W * 0.4), tl = ecTitleLines(xa, W);
      xAxis.name = tl.join('\n'); xAxis.nameGap = 26; grid.bottom = 32 + 16 * tl.length;
      xAxis.nameTextStyle = dictWith(A.nameTextStyle, {lineHeight: 16, verticalAlign: 'top', padding: [0, Math.max(0, lw - 14), 0, 0]});
    } else if (xAxis.name && xAxis.name.length * 6.6 > plotW + 20) {
      var xl = ecTitleLines(xa, plotW + 44); xAxis.name = xl.join('\n'); xAxis.nameGap += 7 * (xl.length - 1); grid.bottom += 22 * (xl.length - 1); xAxis.nameTextStyle = dictWith(A.nameTextStyle, {lineHeight: 15});
    }
    if (!xCat && isNum(xAxis.max) && !(xAxis.max % 10 === 0)) { xAxis.axisLabel = dictWith(xAxis.axisLabel || A.axisLabel, {showMaxLabel: false}); }
    if (xCat) { xAxis.data = cats; xAxis.axisLabel = dictWith(A.axisLabel, {interval: 0, lineHeight: 15, formatter: null, hideOverlap: false}); xAxis.splitLine = {show: false}; }
    if (shape === 'recipe') { xAxis.minInterval = 1; xAxis.interval = 1; xAxis.axisLabel = dictWith(A.axisLabel, {formatter: function (v) { return v % 1 === 0 ? String(v) : ''; }}); xAxis.splitLine = {show: false}; }
    if (shape === 'cycle') { xAxis.interval = 90; }
    if (xa.log && !xCat) { xAxis.axisLabel = dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 1); }}); xAxis.min = null; xAxis.max = null; }
    if (shape === 'tail') { xAxis.interval = 25; }
    if (mag || xa.log) { xAxis.logBase = 10; }
    // SPEC30 package 11: an axis whose description names its ticks (the passes of "Between the
    // passes"): a label at each, no other number
    if (Array.isArray(xa.ticks) && !xCat) {
      var tv = xa.ticks.map(function (k) { return k.value; });
      xAxis.axisLabel = dictWith(A.axisLabel, {customValues: tv, hideOverlap: false, showMinLabel: true, showMaxLabel: true,
        formatter: function (v) { var k = xa.ticks.filter(function (x) { return x.value === v; })[0]; return k ? k.label : ''; }});
      xAxis.axisTick = {customValues: tv, lineStyle: {color: T.soft}}; xAxis.splitLine = {show: false};
    }
    if (wlNames.length) { ecPlaceNames(wlNames, d, box, {left: grid.left, top: grid.top, w: plotW, h: Math.max(40, H - grid.top - grid.bottom),
      x0: box.o.xmin !== undefined ? box.o.xmin : xlo, x1: box.o.xmax !== undefined ? box.o.xmax : xhi, y0: ylo, y1: yhi}); }
    var yName = ya ? ecAxisWords(ya) : '';
    var yAxis = [dictWith(A, {type: yCat ? 'category' : ya && ya.log ? 'log' : 'value', name: yCat ? '' : yName, nameLocation: 'end', nameGap: d.phases && d.phases.length || shape === 'step' && (d.references || []).length ? 32 : 12,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -50]}, min: yCat ? null : ylo, max: yCat ? null : yhi, scale: false})];
    if (yCat) {
      yAxis[0].data = rows; yAxis[0].inverse = true; yAxis[0].axisTick = {show: false};
      yAxis[0].axisLabel = dictWith(A.axisLabel, {formatter: null, color: T.ink, width: Math.min(narrow ? 120 : 200, W * 0.4), overflow: 'break', lineHeight: 14, hideOverlap: false, interval: 0});
      yAxis[0].splitLine = {show: true, lineStyle: {color: T.line, opacity: 0.4}};
    }
    if (ya && ya.log && isNum(ylo) && isNum(yhi)) {
      yAxis[0].logBase = 10; yAxis[0].axisLabel = {show: false}; yAxis[0].splitLine = {show: false}; yAxis[0].axisTick = {show: false};
      series.push({type: 'line', id: 'aux:ticks', data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: rcTicks(ylo, yhi).map(function (t) {
        return {yAxis: t, lineStyle: {color: T.line, type: 'solid', width: 1, opacity: 0.8}, label: {show: true, position: 'start', formatter: String(t), color: T.soft, fontSize: 12, distance: 6}};
      })}});
    }
    if (!yCat) { yAxis[0].axisLabel = dictWith(yAxis[0].axisLabel, {showMaxLabel: false, showMinLabel: shape === 'cycle' ? false : null}); }
    if (wid) {
      // (the numbers drawn over the plot's marks on the card's colour, so a band, a bar or a
      // limit line never covers a digit)
      yAxis[0].axisLabel = dictWith(yAxis[0].axisLabel, {inside: true, verticalAlign: 'bottom', padding: [0, 2, 1, 2], backgroundColor: T.card, showMinLabel: false}); yAxis[0].axisTick = {show: false}; yAxis[0].splitNumber = 4; yAxis[0].z = 6;
      if (grid.left < 6) { yAxis[0].nameTextStyle.padding = [0, 0, 0, 2]; }   // the barrel starts at or left of the box
      var sw = (xa.strip || [0, 0])[1];
      xAxis.splitLine = {show: false};
      // the strip drawing's ruler at this size: the same step and the same numbers (03_drawings)
      var ppm = ctx.strip ? ctx.strip.ppm : plotW / ((sw || 1)), step = [50, 100, 200, 250, 500].filter(function (st) { return st * ppm >= 28; })[0] || 500, tks = [], tls = [];
      for (var tt = 0; tt <= sw + 0.1; tt += step) { tks.push(tt); if (tt % (step * 2) === 0 || step * ppm >= 55) { tls.push(tt); } }
      xAxis.axisLabel = dictWith(A.axisLabel, {customValues: tls, hideOverlap: false, showMinLabel: true, showMaxLabel: true, formatter: function (v) { return String(Math.round(v)); }});
      xAxis.axisTick = {customValues: tks, lineStyle: {color: T.soft}};
      // the strip, shaded across the plot (as on the hand-drawn chart); not where a shaded band
      // between two lines is the chart's own fill (it would vanish into the strip's shade)
      if (!(d.references || []).some(function (r) { return r.between; })) series.push({type: 'line', id: 'aux:strip', data: [], silent: true, symbol: 'none', z: 0, tooltip: {show: false},
        markArea: {silent: true, data: [[{xAxis: 0, itemStyle: {color: T.strip, opacity: 0.45}}, {xAxis: sw}]]}});
    }
    if (yCat && narrow && !xa.log) { xAxis.splitNumber = 2; }   // a phone: fewer numbers that never meet
    if (shape === 'loads') { yAxis = [{type: 'value', show: false, min: -1, max: 1}]; }
    if (y2R) {
      yAxis.push(dictWith(A, {type: 'value', name: ecAxisWords(y2), nameLocation: 'end', position: 'right', min: y2.min, max: y2.max, splitLine: {show: false}, axisLabel: dictWith(A.axisLabel, {showMaxLabel: false}),
        nameGap: d.phases && d.phases.length ? 32 : 12, nameTextStyle: {color: T.ink, fontSize: 12, align: 'right', padding: [0, -46, 0, 0]}}));
    }
    // the y title sits above the plot at its left; its x lies under the axis labels
    if (!yCat && yAxis[0].name && !(wid && grid.left < 6)) { yAxis[0].nameTextStyle.padding = [0, 0, 0, -(grid.left - 6)]; }
    // references: limit lines and bands, with their own tips
    // (a step response's references are times: lines across the time axis)
    var yNum = !yCat && shape !== 'loads' && shape !== 'step';
    (d.references || []).forEach(function (r) {
      var col = r.colour ? ecCol(T, r.colour) : T.soft, ls = {color: col, type: r.dash === 'solid' ? 'solid' : r.dash === 'dotted' ? [2, 3] : [7, 4], width: 1.6};
      var lab = r.label || '';
      if (isNum(r.value) && (r.values || [r.value]).length) {
        (r.values || [r.value]).forEach(function (v, j) {
          var it = yNum ? {yAxis: v} : {xAxis: v};
          it.tip = r.tip || lab; it.lineStyle = ls;
          // a limit line's name on the side of the line away from the top of the plot (where the
          // names of the phases are)
          var upper = yNum && isNum(ylo) && isNum(yhi) && (v - ylo) / ((yhi - ylo) || 1) > 0.5;
          // a line across a row chart: its name above the plot at the line (the rows run from the
          // top, so that is the line's start), never in the row of the axis numbers
          var words = r.values && r.values.length > 1 && r.tip ? r.tip : lab;
          it.label = {show: !!lab && j === 0 && !box.o.refKey, formatter: words, color: col, fontSize: 12, fontWeight: 600, position: yNum ? (upper ? 'insideEndBottom' : 'insideEndTop') : yCat ? 'start' : 'end', distance: 4};
          frame.markLine.data.push(it);
        });
      } else if (isNum(r.from) && isNum(r.to)) {
        var a = yNum ? {yAxis: r.from} : {xAxis: r.from}, b = yNum ? {yAxis: r.to} : {xAxis: r.to};
        a.tip = r.tip || lab; a.itemStyle = {color: T.panel, opacity: 0.85}; a.label = {show: !!lab, formatter: lab, color: T.soft, fontSize: 12, position: 'top', distance: 6};
        frame.markArea.data.push([a, b]);
      }
    });
    if (wid) { frame.markLine.silent = true; }   // a width chart names its limit lines in its key; the bars take the pointer
    // the phases of the coil (time charts): a dashed line where each begins, its name above
    // (their own series, silent: a phase line never takes a point's tooltip)
    if (d.phases && d.phases.length && d.x_kind === 'time') {
      var ph = {type: 'line', id: 'aux:phases', data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: []}, markArea: {silent: true, data: []}};
      ecPhaseMarks(box, ph, T, plotW, ctx.zoom);
      series.push(ph);
    }
    // the hatched passes of a pass view, with the reason in their tooltip
    // the pinned pass: a band on its category or its step
    if (box.o.pass && ecCtl(box.o.fam, 'pin_pass') && S.ix.pass && ecHasPass(box, S.ix.pass)) {
      if (xCat || yCat) { series.push(ecPinSeries(box, T, xCat ? 'x' : 'y', xCat ? catIdx({pass_id: S.ix.pass}) : ecPinRow(box, rows))); }
      else {
        var px = null; d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.pass_id === S.ix.pass && px === null) { px = q.x; } }); });
        if (px !== null) { frame.markArea.data.push([{xAxis: px - 0.42, itemStyle: {color: T.pinBg, borderColor: T.pin, borderWidth: 1}, tip: 'Pinned: ' + ecPassName(box, S.ix.pass), label: {show: true, formatter: 'pinned', color: T.ink, fontSize: 11, position: 'insideTop'}}, {xAxis: px + 0.42}]); }
      }
    }
    // labels at the right ends of lines, pushed apart so that none overlaps another
    // pass levels: a thin line joins the two levels of each pass (today's chart); a pass that is
    // not credible says so in its row's name
    var src = box.o.src || {};
    if (src.type === 'width_band') {
      (d.references || []).forEach(function (r) {
        if (!r.between || r.between.some(function (id) { return hid[id]; })) { return; }
        var ls = r.between.map(function (id) { var x = d.series.filter(function (q) { return q.id === id; })[0]; return x ? ecDense(box, x) || [] : []; });
        if (!ls[0].length || !ls[1].length) { return; }
        var poly = ls[0].concat(ls[1].slice().reverse());
        series.push({type: 'custom', id: 'aux:band', z: 1, data: [{value: [poly[0][0], poly[0][1]], tip: r.tip || ''}], encode: {x: 0, y: 1},
          renderItem: function (params, api) { return {type: 'polygon', shape: {points: poly.map(function (q) { return api.coord(q); })}, style: {fill: T.panel, opacity: 0.85}}; }});
      });
    }
    if (src.type === 'pass_levels' && !hid['with'] && !hid['without']) {   // no bar to a hidden end
      series.push({type: 'custom', id: 'aux:join', silent: true, z: 2, tooltip: {show: false}, encode: {x: [0, 2], y: 1}, renderItem: ecSpanItem(T.soft, 'plain', 0),
        data: (src.rows || []).filter(function (r) { return isNum(r.with_feedback) && isNum(r.compliance_only); }).map(function (r) { return [Math.abs(r.with_feedback), r.label, Math.abs(r.compliance_only)]; })});
    }
    if (src.type === 'pass_levels') {
      yAxis[0].axisLabel.formatter = function (lab) {
        var row = (src.rows || []).filter(function (r) { return r.label === lab; })[0];
        if (!row || row.credible !== false) { return lab; }
        return /\)$/.test(lab) ? lab.slice(0, -1) + ', not credible)' : lab + ' (not credible)';
      };
    }
    var zoom = ctx.zoom;
    // zoomed in: the axis ends are not round numbers, so they are not labelled
    if (zoom && !xCat) { xAxis.axisLabel = dictWith(xAxis.axisLabel || A.axisLabel, {showMinLabel: false, showMaxLabel: false}); }
    var grids = [grid];
    if (two) {
      // the roll crown in a small panel below the bending, one time axis for both (today's chart)
      var g1 = dictWith(grid, {top: H - 56 - CROWN_H, bottom: 56});
      grids = [grid, g1];
      var x0 = dictWith(xAxis, {gridIndex: 0, name: '', axisLabel: {show: false}, axisTick: {show: false}});
      xAxis = [x0, dictWith(xAxis, {gridIndex: 1})];
      yAxis[1] = dictWith(A, {type: 'value', gridIndex: 1, name: ecAxisWords(y2), nameLocation: 'end', nameGap: 8, min: y2.min, max: y2.max, splitNumber: 2,
        axisLabel: dictWith(A.axisLabel, {showMaxLabel: false}), nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -(grid.left - 6)]}});
      series.forEach(function (x) { if (x.yAxisIndex === 1) { x.xAxisIndex = 1; } });
      var ph0 = series.filter(function (x) { return x.id === 'aux:phases'; })[0];
      if (ph0) { series.push({type: 'line', id: 'aux:phases1', xAxisIndex: 1, yAxisIndex: 1, data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: ph0.markLine.data.slice()}}); }
    }
    if (endLabs.length) {
      endLabs.forEach(function (lb) { var g = two && lb.yIdx ? grids[1] : grid; lb.gt = g.top; lb.gh = two && lb.yIdx ? CROWN_H : plotH; });
      ecEndLabels(endLabs, yAxis, y2R ? 48 : 8, plotW / (((isNum(xhi) ? xhi : 1) - (isNum(xlo) ? xlo : 0)) || 1));
    }
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}},
      grid: two ? grids : grid, xAxis: xAxis, yAxis: yAxis, series: series, tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    if (two) { opt.axisPointer = {link: [{xAxisIndex: 'all'}]}; xAxis.forEach(function (a) { a.axisPointer = dictWith(a.axisPointer || {}, {show: true}); }); }
    if (d.x_kind === 'time') {
      // the window in time: an inside dataZoom that ECharts itself does not move (an enabled one
      // takes the mouse wheel from the page in this version, even with wheel zoom off); the
      // buttons, the presets and a drag on desktop (ecPan) set it
      opt.dataZoom = [{type: 'inside', xAxisIndex: two ? [0, 1] : 0, filterMode: 'none', disabled: true, zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false,
        startValue: zoom ? zoom.from : xlo, endValue: zoom ? zoom.to : xhi}];
      if (zoom) { yAxis[0].min = null; yAxis[0].max = null; yAxis[0].scale = true; if (yAxis[1]) { yAxis[1].min = null; yAxis[1].max = null; yAxis[1].scale = true; } }
    }
    return {option: opt, sers: sers, plotW: plotW, grid0: grid};
  }
  function ecBarLabel(v, ya, xa, yCat, narrow) {
    var x = yCat ? v[0] : v[1], a = yCat ? xa : ya;
    if (!isNum(x)) { return ''; }
    if (a && a.unit === '°C') { return narrow ? String(Math.round(x)) : Math.round(x) + ' °C'; }
    return sig(x, a && a.unit === '%' ? 2 : 3) + (a && a.unit ? (a.unit === '%' ? ' %' : ' ' + a.unit) : '');
  }
  // the records: the marks of one row a little apart, as today's chart draws them
  function ecRecOff(box, sid, q) {
    var c = box.o.src;
    if (!c || c.type !== 'records') { return 0; }
    var row = q ? (c.rows || []).filter(function (r) { return r.label === q.y; })[0] : null;
    if (!row) { return 0; }
    var n = row.points.length, k = 0;
    row.points.forEach(function (p, i) { if (p.kind === sid) { k = i; } });
    return (k - (n - 1) / 2) * 10;
  }
  // a zone of a flatness roll: a bar from 0 to the reading across the zone (an outline at 0 where
  // the zone does not cover the strip)
  function ecZoneItem(col, open, T) {
    return function (params, api) {
      var a = api.coord([api.value(0), 0]), b = api.coord([api.value(2), api.value(1)]), none = api.value(4) === 1;
      var x = a[0] + 1, w = Math.max(1, b[0] - a[0] - 2);
      if (none) { return {type: 'rect', shape: {x: x, y: a[1] - 2, width: w, height: 4}, style: {fill: 'none', stroke: T.soft, lineWidth: 1}}; }
      var y = Math.min(a[1], b[1]), h = Math.max(1, Math.abs(a[1] - b[1]));
      return {type: 'rect', shape: {x: x, y: y, width: w, height: h}, style: open ? {fill: T.card, stroke: col, lineWidth: 2} : {fill: col}};
    };
  }
  // the names of the lines of a width chart beside their marked points: the first place around
  // the point (right or left, above or below, near or a little farther) that no line crosses and
  // no other name takes; pixels from the plot box and the axis ranges
  function ecPlaceNames(names, d, box, g) {
    if (!names.every(function (n) { return n.q && isNum(n.q.x) && isNum(n.q.y); }) || !isNum(g.x0) || !isNum(g.x1) || !isNum(g.y0) || !isNum(g.y1)) { return; }
    var px = function (x) { return g.left + g.w * (x - g.x0) / ((g.x1 - g.x0) || 1); }, py = function (y) { return g.top + g.h * (1 - (y - g.y0) / ((g.y1 - g.y0) || 1)); };
    var lines = d.series.map(function (s) { return (ecDense(box, s) || ecPts(box, s).map(function (q) { return [q.x, q.y]; })).filter(function (p) { return isNum(p[0]) && isNum(p[1]); }).map(function (p) { return [px(p[0]), py(p[1])]; }); });
    var segHits = function (r, a, b) {   // a segment against a box: sampled every 2 px
      var n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / 2));
      for (var i = 0; i <= n; i++) { var x = a[0] + (b[0] - a[0]) * i / n, y = a[1] + (b[1] - a[1]) * i / n; if (x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]) { return true; } }
      return false;
    };
    var taken = [];
    names.forEach(function (n) {
      var P = [px(n.q.x), py(n.q.y)], tw = n.text.length * 6.6 + 4, th = 15, best = null;
      var cand = [];
      [8, 20, 36, 60].forEach(function (dx) { [-6, 6, -20, 20, -36, 36].forEach(function (dy) { cand.push([dx, dy], [-dx, dy]); }); });
      cand.forEach(function (o) {
        var L = o[0] > 0 ? P[0] + o[0] : P[0] + o[0] - tw, Tp = o[1] < 0 ? P[1] + o[1] - th : P[1] + o[1], r = [L, Tp, L + tw, Tp + th];
        if (r[0] < g.left + 2 || r[2] > g.left + g.w - 2 || r[1] < g.top + 2 || r[3] > g.top + g.h - 2) { return; }
        var hits = 0, rr = [r[0] - 3, r[1] - 3, r[2] + 3, r[3] + 3];
        lines.forEach(function (l) { for (var i = 1; i < l.length; i++) { if (segHits(rr, l[i - 1], l[i])) { hits++; break; } } });
        // (nor beside another line's marked point, where it would read as that line's name)
        var dist = function (X) { var dx = Math.max(r[0] - X[0], 0, X[0] - r[2]), dy = Math.max(r[1] - X[1], 0, X[1] - r[3]); return Math.sqrt(dx * dx + dy * dy); };
        names.forEach(function (m) { if (m !== n && dist([px(m.q.x), py(m.q.y)]) < dist(P) + 10) { hits++; } });
        taken.forEach(function (t) { if (r[0] < t[2] + 4 && r[2] > t[0] - 4 && r[1] < t[3] + 2 && r[3] > t[1] - 2) { hits += 2; } });
        if (!best || hits < best.hits) { best = {hits: hits, r: r}; }   // (the nearest clear place: the candidates go outward)
      });
      if (!best) { return; }
      taken.push(best.r);
      // a label's position: from the top left of the mark's own box (8 px)
      n.dots.data = n.dots.data.map(function (o, i) {
        return i ? o : dictWith(o, {label: {show: true, position: [best.r[0] - (P[0] - 4), best.r[1] - (P[1] - 4)], align: 'left', verticalAlign: 'top', color: n.col, fontSize: 12, fontWeight: 600, formatter: '{n|' + n.text + '}', rich: {n: {color: n.col, fontSize: 12, fontWeight: 600}}}});
      });
    });
  }
  function ecSpanItem(col, kind, off, T) {
    return function (params, api) {
      var a = api.coord([api.value(0), api.value(1)]), b = api.coord([api.value(2), api.value(1)]), y = a[1] + (off || 0);
      if (kind === 'range' || kind === 'rangeopen') {     // a possible range: a bar 14 px high
        return {type: 'rect', shape: {x: a[0], y: y - 7, width: Math.max(1, b[0] - a[0]), height: 14}, style: kind === 'rangeopen' ? {fill: (T || {}).card || '#fff', stroke: col, lineWidth: 2} : {fill: col, opacity: 0.85}};
      }
      // a span a pointer can reach: a clear band of 10 px around it takes the pointer
      var hit = {type: 'rect', shape: {x: a[0] - 4, y: y - 5, width: Math.max(8, b[0] - a[0] + 8), height: 10}, style: {fill: 'rgba(0,0,0,0)'}};
      if (kind === 'bar') { return {type: 'group', children: [hit, {type: 'rect', shape: {x: a[0], y: y - 4, width: Math.max(1, b[0] - a[0]), height: 8}, style: {fill: 'none', stroke: col, lineWidth: 2}}]}; }
      if (kind === 'plain') { return {type: 'line', shape: {x1: a[0], y1: y, x2: b[0], y2: y}, style: {stroke: col, lineWidth: 1}}; }
      var w = kind === 'thin' ? 1.4 : 2;
      return {type: 'group', children: [kind === 'thin' ? {type: 'group', children: []} : hit, {type: 'line', shape: {x1: a[0], y1: y, x2: b[0], y2: y}, style: {stroke: col, lineWidth: w}},
        {type: 'line', shape: {x1: a[0], y1: y - 4, x2: a[0], y2: y + 4}, style: {stroke: col, lineWidth: w}},
        {type: 'line', shape: {x1: b[0], y1: y - 4, x2: b[0], y2: y + 4}, style: {stroke: col, lineWidth: w}}]};
    };
  }
  function ecPinRow(box, rows) {
    var row = null;
    box.desc.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.pass_id === S.ix.pass && row === null) { row = q.y; } }); });
    return rows.indexOf(row);
  }
  function ecPinSeries(box, T, dim, idx) {
    return {type: 'custom', id: 'ecpin', silent: true, z: 0, data: [[idx]], encode: dim === 'x' ? {x: 0} : {y: 0},
      renderItem: function (params, api) {
        var c = params.coordSys, at = dim === 'x' ? api.coord([idx, 0]) : api.coord([0, idx]), size = api.size(dim === 'x' ? [1, 0] : [0, 1]);
        var band = (dim === 'x' ? size[0] : size[1]) * 0.86;
        var shape = dim === 'x' ? {x: at[0] - band / 2, y: c.y, width: band, height: c.height} : {x: c.x, y: at[1] - band / 2, width: c.width, height: band};
        return {type: 'rect', shape: shape, style: {fill: T.pinBg, stroke: T.pin, lineWidth: 1}};
      }};
  }
  function ecPhaseMarks(box, frame, T, plotW, zoom) {
    // a dashed line where each phase begins; each phase's name above it where the name fits in
    // the phase's own width at this window, else no name (never a name standing for others):
    // every phase is in the read-out and the "chart as a list" in its own words
    var d = box.desc, t0 = zoom ? zoom.from : 0, t1 = zoom ? zoom.to : (d.x_axis.max || d.total_s || d.t_end || 1);
    var k = plotW / ((t1 - t0) || 1);
    d.phases.forEach(function (ph) {
      if (ph.start > 0) { frame.markLine.data.push({xAxis: ph.start, lineStyle: {color: T.soft, type: [3, 3], width: 1, opacity: 0.8}, label: {show: false}, tip: 'Start of the phase: ' + ph.name}); }
      var a = Math.max(ph.start, t0), b = Math.min(ph.end, t1);
      if (b <= a || (b - a) * k < 6.4 * ph.name.length + 8) { return; }
      frame.markArea.data.push([{xAxis: a, tip: ph.tip || ph.name, itemStyle: {color: 'transparent'}, label: {show: true, formatter: ph.name, position: 'top', color: T.soft, fontSize: 12, distance: 4}}, {xAxis: b}]);
    });
  }
  // end labels: today's rule (push apart, keep inside the plot), as an offset of each label
  function ecEndLabels(labs, yAxis, dist, kx) {
    [0, 1].forEach(function (g) { var some = labs.filter(function (lb) { return (lb.yIdx || 0) === g; }); if (some.length) { ecEndLabelsIn(some, yAxis, some[0].gt, some[0].gh, dist, kx); } });
  }
  function ecEndLabelsIn(labs, yAxis, gtop, plotH, dist, kx) {
    var grid = {top: gtop};
    var yPix = function (lb) {
      var ax = yAxis[lb.yIdx] || yAxis[0], lo = ax.min, hi = ax.max, v = lb.y;
      if (!isNum(v) || !isNum(lo) || !isNum(hi) || hi === lo) { return grid.top + plotH / 2; }
      if (ax.type === 'log') { lo = Math.log(lo); hi = Math.log(hi); v = Math.log(v); }
      return grid.top + plotH * (1 - (v - lo) / (hi - lo));
    };
    labs.forEach(function (lb) { lb.ls = wrapLines(lb.text, 136, 12).slice(0, 3); lb.hh = lb.ls.length * 14; lb.y0 = yPix(lb); lb.yy = lb.y0 - (lb.hh - 14) / 2; });
    labs.sort(function (a, b) { return a.y0 - b.y0; });
    var prev = grid.top - 8;
    labs.forEach(function (lb) { lb.yy = Math.max(lb.yy, prev); prev = lb.yy + lb.hh + 4; });
    for (var j = labs.length - 1; j >= 0; j--) { var lim = j === labs.length - 1 ? grid.top + plotH + 8 - labs[j].hh : labs[j + 1].yy - labs[j].hh - 4; if (labs[j].yy > lim) { labs[j].yy = lim; } }
    labs.forEach(function (lb) {
      lb.ser.endLabel = {show: true, formatter: lb.ls.join('\n'), color: lb.col, fontSize: 12, fontWeight: 600, lineHeight: 14, distance: dist + (lb.past ? Math.round(lb.past * kx) : 0), align: 'left',
        offset: [0, Math.round(lb.yy + (lb.hh - 14) / 2 - lb.y0)]};
    });
  }
  // the published foil case on one line (card type "loads", today's layout): the two models'
  // points with their names in their colours above the line, the published figure and the
  // range of the equations below it, each name clear of the others and inside the chart box
  function ecLoads(box, ctx) {
    var d = box.desc, T = ctx.T, W = ctx.w, H = ctx.h, xa = d.x_axis || {}, hid = S.ix.hidden[box.id] || {};
    var lo = Math.floor(xa.min / 10) * 10, hi = Math.ceil(xa.max / 10) * 10, L = 16, R = 16, plotW = W - L - R;
    var px = function (v) { return (v - lo) / ((hi - lo) || 1) * plotW; };
    var labs = [], series = [], sers = [];
    (d.references || []).forEach(function (r) {
      if (isNum(r.value)) { labs.push({x: r.value, text: r.label || '', side: 1, col: T.ink, bold: true, centre: true, ref: r}); }
      else if (isNum(r.from) && isNum(r.to)) { labs.push({x: r.from, x2: r.to, text: (r.label || '') + ': ' + Math.round(r.from) + ' to ' + Math.round(r.to), side: 1, col: T.soft, ref: r}); }
    });
    d.series.forEach(function (s) {
      if (hid[s.id]) { return; }
      var q = ecPts(box, s)[0];
      if (q && isNum(q.x)) { labs.push({x: q.x, text: s.label + ' ' + Math.round(q.x), side: -1, col: ecCol(T, (s.mark || {}).colour), bold: true}); }
    });
    // each name: its span in pixels, then the first row of its side where it meets no other
    var rows = {'-1': [], '1': []};
    labs.forEach(function (lb) {
      var w = lb.text.length * 6.7 + 4, at = px(lb.x), a;
      if (lb.centre) { a = at - w / 2; } else if (lb.x2 !== undefined) { a = at + w > plotW ? px(lb.x2) - w : at; } else { a = at < plotW * 0.6 ? at - 6 : at + 6 - w; }
      a = Math.max(0, Math.min(plotW - w, a));
      var row = 0;
      while (rows[lb.side].some(function (q) { return q.r === row && a < q.b + 8 && a + w > q.a - 8; })) { row += 1; }
      rows[lb.side].push({a: a, b: a + w, r: row});
      lb.a = a; lb.row = row;
    });
    var up = Math.max.apply(null, [0].concat(rows['-1'].map(function (q) { return q.r + 1; }))), down = Math.max.apply(null, [0].concat(rows['1'].map(function (q) { return q.r + 1; })));
    var band = 24, top = 18 + 17 * up, axisOff = 12 + 17 * down;
    var grid = {left: L, right: R, top: top, height: band};
    var k = 2 / band;                                       // pixels to the hidden y axis (-1 .. 1)
    var frame = {type: 'line', id: 'ecframe', data: [], symbol: 'none', z: 1, markLine: {symbol: 'none', data: []}, markArea: {data: []}};
    // the number line itself: silent (it never takes a point's tooltip)
    series.push({type: 'line', id: 'aux:line', data: [], symbol: 'none', z: 1, silent: true, tooltip: {show: false},
      markLine: {symbol: 'none', silent: true, data: [{yAxis: 0, lineStyle: {color: T.soft, type: 'solid', width: 1}, label: {show: false}}]}});
    series.push(frame);
    labs.forEach(function (lb) {
      if (!lb.ref) { return; }
      if (lb.x2 === undefined) { frame.markLine.data.push({xAxis: lb.x, tip: lb.ref.tip || lb.text, lineStyle: {color: lb.ref.colour ? ecCol(T, lb.ref.colour) : T.ink, type: [7, 4], width: 1.6}, label: {show: false}}); }
      else { frame.markArea.data.push([{xAxis: lb.x, tip: lb.ref.tip || lb.text, itemStyle: {color: T.panel, opacity: 0.9}, label: {show: false}}, {xAxis: lb.x2}]); }
    });
    d.series.forEach(function (s) {
      if (hid[s.id]) { return; }
      var m = s.mark || {}, col = ecCol(T, m.colour), open = m.fill === 'open', items = [];
      var data = ecPts(box, s).map(function (q, i) { if (q.tip) { items.push({x: q.x, y: 0, tip: q.tip, pid: null, di: i}); } return {value: [q.x, 0], tip: q.tip || '', pid: null}; });
      series.push({type: 'scatter', id: 's:' + s.id, name: s.label, z: 3, data: data, symbol: ecSym(m.shape), symbolSize: 11, emphasis: {scale: 1.4},
        itemStyle: {color: open ? T.card : col, borderColor: open ? col : T.card, borderWidth: open ? 2 : 1}});
      sers.push({sid: s.id, label: s.label, eIdx: series.length - 1, items: items, pass: false});
    });
    // the names, each its own silent label series (a series' own label colour and alignment)
    labs.forEach(function (lb, i) {
      var ypx = lb.side < 0 ? -(band / 2 + 10 + 17 * lb.row) : band / 2 + 12 + 17 * lb.row;
      var x = lo + (lb.a / plotW) * (hi - lo);
      series.push({type: 'scatter', id: 'aux:name' + i, silent: true, clip: false, z: 4, symbolSize: 0, tooltip: {show: false}, data: [[x, -ypx * k]],
        label: {show: true, position: 'inside', align: 'left', verticalAlign: 'middle', formatter: '{n|' + lb.text + '}', rich: {n: {color: lb.col, fontSize: 12, fontWeight: lb.bold ? 600 : 400}}}});
    });
    var A = ecAxisBase(T, W < 600);
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}}, grid: grid,
      xAxis: dictWith(A, {type: 'value', min: lo, max: hi, offset: axisOff, axisLine: {show: false}, axisTick: {show: false}, splitLine: {show: false}, name: ecAxisWords(xa), nameLocation: 'middle', nameGap: 28}),
      yAxis: {type: 'value', show: false, min: -1, max: 1}, series: series,
      tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    void H;
    return {option: opt, sers: sers, plotW: plotW, grid0: grid};
  }
  // the valve map of a flatness loop: one row per valve, one rectangle per span of constant level
  // (shade by level, a line where the level changes, "no authority" written on a blocked valve's
  // row), and under it, on the same time axis, the largest zone error as a line
  function ecValvesRows(box) { return (((box.o.src || {}).levels || [])[0] || []).length; }
  function ecValvesRowH(n) { return Math.max(5, Math.min(14, Math.floor(190 / Math.max(1, n)))); }
  function ecValvesHeight(box) { var n = ecValvesRows(box); return 44 + n * ecValvesRowH(n) + 44 + 70 + 56; }
  function ecValves(box, ctx) {
    var d = box.desc, c = box.o.src || {}, T = ctx.T, W = ctx.w, narrow = W < 600, hid = S.ix.hidden[box.id] || {}, zoom = ctx.zoom;
    var n = ecValvesRows(box), rowH = ecValvesRowH(n), mapH = n * rowH, errH = 70, t1 = d.x_axis.max || 1;
    var dead = c.no_authority || [], every = narrow ? Math.max(1, Math.ceil(n / 7)) : rowH >= 13 ? 1 : 2;
    var g0 = {left: 40, right: 14, top: 44, height: mapH}, g1 = {left: 40, right: 14, top: 44 + mapH + 44, height: errH};
    var A = ecAxisBase(T, narrow), series = [], sers = [];
    var lev = d.series.filter(function (x) { return x.id === 'level'; })[0], er = d.series.filter(function (x) { return x.id === 'error'; })[0];
    if (lev && !hid.level) {
      var col = ecCol(T, (lev.mark || {}).colour), items = [];
      var data = ecPts(box, lev).map(function (q, i) { items.push({x: q.x, y: q.y, tip: q.tip, pid: null, di: i}); return {value: [q.x, q.y, q.x2, q.value, i], tip: q.tip || ''}; });
      series.push({type: 'custom', id: 's:level', name: lev.label, xAxisIndex: 0, yAxisIndex: 0, clip: true, z: 2, encode: {x: [0, 2], y: 1}, data: data,
        renderItem: function (params, api) {
          var a = api.coord([api.value(0), api.value(1)]), b = api.coord([api.value(2), api.value(1)]), hh = api.size([0, 1])[1], y = a[1] - hh / 2;
          var lv = api.value(3), z = api.value(1), w = Math.max(1, b[0] - a[0]), kids = [
            {type: 'rect', shape: {x: a[0], y: y, width: w, height: hh - 1}, style: {fill: col, opacity: 0.1 + 0.9 * Math.pow(lv, 2.2)}},
            {type: 'rect', shape: {x: a[0], y: y, width: w, height: hh - 1}, style: {fill: 'none', stroke: T.line, lineWidth: 0.6}}];
          if (api.value(2) < t1 - 1e-9) { kids.push({type: 'line', shape: {x1: b[0], y1: y, x2: b[0], y2: y + hh - 1}, style: {stroke: T.ink, lineWidth: 1}}); }
          if (dead[z - 1] && api.value(0) <= 0 && hh >= 9) { kids.push({type: 'text', style: {x: a[0] + 4, y: y + hh / 2, text: 'no authority (blocked)', fill: T.ink, font: '12px ' + EC_FONT, verticalAlign: 'middle'}}); }
          return {type: 'group', children: kids};
        }});
      sers.push({sid: 'level', label: lev.label, eIdx: series.length - 1, items: items, pass: false});
    }
    var emax = 1;
    if (er && !hid.error) {
      var ecol = ecCol(T, (er.mark || {}).colour), dense = ecDense(box, er) || [], eitems = [];
      dense.forEach(function (q) { if (isNum(q[1])) { emax = Math.max(emax, q[1]); } });
      series.push({type: 'line', id: 's:error', name: er.label, xAxisIndex: 1, yAxisIndex: 1, silent: true, symbol: 'none', z: 2, data: dense, lineStyle: {color: ecol, width: 2}});
      series.push({type: 'scatter', id: 's:error:pts', name: er.label, xAxisIndex: 1, yAxisIndex: 1, z: 3, symbolSize: 9, itemStyle: {color: ecol, borderColor: T.card, borderWidth: 1},
        data: ecPts(box, er).map(function (q, i) { eitems.push({x: q.x, y: q.y, tip: q.tip, pid: null, di: i}); return {value: [q.x, q.y], tip: q.tip || ''}; })});
      sers.push({sid: 'error', label: er.label, eIdx: series.length - 1, items: eitems, pass: false});
    }
    var xb = {type: 'value', min: 0, max: t1, splitLine: {show: false}};
    var x0 = dictWith(A, dictWith(xb, {gridIndex: 0, axisLabel: {show: false}, axisTick: {show: false}}));
    var x1 = dictWith(A, dictWith(xb, {gridIndex: 1, name: ecAxisWords(d.x_axis), nameLocation: 'middle', nameGap: 30}));
    if (zoom) { x1.axisLabel = dictWith(A.axisLabel, {showMinLabel: false, showMaxLabel: false}); }
    var y0 = dictWith(A, {type: 'value', gridIndex: 0, min: 0.5, max: n + 0.5, inverse: true, interval: 1, splitLine: {show: false}, axisTick: {show: false},
      name: ecAxisWords(d.y_axis) + ' (control zone), 1 at the top', nameLocation: 'start', nameGap: 12,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -34]},
      axisLabel: dictWith(A.axisLabel, {hideOverlap: false, customValues: Array.apply(null, Array(n)).map(function (x, i) { return i + 1; }).filter(function (v) { return (v - 1) % every === 0; }), formatter: function (v) { return String(v); }})});
    var y1 = dictWith(A, {type: 'value', gridIndex: 1, min: 0, max: emax, splitNumber: 2, name: er ? er.label : '', nameLocation: 'end', nameGap: 10,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -34]}, axisLabel: dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 2); }})});
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}}, grid: [g0, g1], xAxis: [x0, x1], yAxis: [y0, y1], series: series,
      axisPointer: {link: [{xAxisIndex: 'all'}]}, tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }}),
      dataZoom: [{type: 'inside', xAxisIndex: [0, 1], filterMode: 'none', disabled: true, zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false,
        startValue: zoom ? zoom.from : 0, endValue: zoom ? zoom.to : t1}]};
    return {option: opt, sers: sers, plotW: W - 54, grid0: g0};
  }
  // "Thinner or thicker": one small chart per quantity, in one instance
  function ecMultiples(box, ctx) {
    var list = box.desc, T = ctx.T, W = ctx.w, cols = W >= 900 ? 4 : W >= 520 ? 2 : 1, cw = W / cols, ch = 250;
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label}}, title: [], grid: [], xAxis: [], yAxis: [], series: [],
      tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    var sers = [], A = ecAxisBase(T, true);
    list.forEach(function (d, g) {
      var c = g % cols, r = Math.floor(g / cols), left = c * cw, top = r * ch;
      var cats = d.x_axis.categories, catIdx = function (pid) { for (var i = 0; i < cats.length; i++) { if (cats[i].pass_id === pid) { return i; } } return null; };
      opt.title.push({text: d.y_axis.title + ' (' + d.y_axis.unit_label + ')', left: left + 6, top: top + 2, textStyle: {color: T.ink, fontSize: 13, fontWeight: 600, width: cw - 18, overflow: 'break', lineHeight: 16}});
      opt.grid.push({left: left + 52, width: cw - 52 - 16, top: top + 52, height: ch - 52 - 70});
      opt.xAxis.push(dictWith(A, {type: 'category', gridIndex: g, data: cats.map(function (c) { var code = ecPassCode(c.pass_id); return (code ? code + '\n' : '') + c.label; }),
        name: d.x_axis.title, nameLocation: 'middle', nameGap: 44, axisLabel: dictWith(A.axisLabel, {interval: 0, lineHeight: 15, fontSize: cats.length > 6 && cw < 300 ? 11 : 12, formatter: null, hideOverlap: false}), splitLine: {show: false}}));
      opt.yAxis.push(dictWith(A, {type: 'value', gridIndex: g, min: d.y_axis.min, max: d.y_axis.max, splitNumber: 3, axisLabel: dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 3); }})}));
      var s = d.series[0], pts = s.points, items = [];
      // hatched passes: a hatched band at the pass, its reason in the tooltip and the list
      var hatched = d.hatched || [], lines = (d.text_alternative || {}).lines || [];
      if (hatched.length) {
        [d.y_axis.max, d.y_axis.min].forEach(function (v, j) {
          if (!isNum(v) || (j === 1 && v >= 0)) { return; }
          opt.series.push({type: 'bar', xAxisIndex: g, yAxisIndex: g, barWidth: 24, z: 1, barGap: '-100%', data: hatched.map(function (h, i) { return {value: [catIdx(h.pass_id), v], tip: lines[i] || h.words}; }),
            itemStyle: {color: T.card, opacity: 0.85, decal: {symbol: 'rect', symbolSize: 1, dashArrayX: [1, 0], dashArrayY: [2, 4], rotation: -Math.PI / 4, color: T.soft}}});
        });
      }
      if (box.o.pass && ecCtl(box.o.fam, 'pin_pass') && S.ix.pass && catIdx(S.ix.pass) !== null) { var ps = ecPinSeries(box, T, 'x', catIdx(S.ix.pass)); ps.id = 'ecpin:' + g; ps.xAxisIndex = g; ps.yAxisIndex = g; opt.series.push(ps); }
      opt.series.push({type: 'line', id: 'q:' + d.chart_id, name: s.label, xAxisIndex: g, yAxisIndex: g, z: 3, data: pts.map(function (q, i) {
        items.push({x: q.x, y: q.y, tip: q.tip, pid: q.pass_id, di: i});
        return {value: [catIdx(q.pass_id), q.y], tip: q.tip, pid: q.pass_id};
      }), symbol: 'circle', symbolSize: 9, lineStyle: {color: ecCol(T, 'blue'), width: 2}, itemStyle: {color: ecCol(T, 'blue'), borderColor: T.card, borderWidth: 1}, emphasis: {scale: 1.5}});
      sers.push({sid: d.chart_id, label: d.y_axis.title, eIdx: opt.series.length - 1, items: items, pass: true});
    });
    return {option: opt, sers: sers, plotW: cw};
  }
  // the tooltip: the point's own words (the description's tip); where other lines of the chart
  // lie within a few pixels at the same x, their words too, so that none is hidden
  function ecTipHtml(box, p) {
    var tip = p.data && p.data.tip;
    if (p.componentType === 'markLine' || p.componentType === 'markArea') { return esc((p.data && p.data.tip) || ''); }
    if (!tip) { return ''; }
    var r = EC.reg[box.id], out = [tip];
    if (r && r.model && p.data && p.data.value && isNum(p.data.value[0])) { ecNear(r, p.seriesIndex, p.dataIndex, 10).forEach(function (t) { out.push(t); }); }
    return out.map(esc).join('<br>');
  }
  // the words of the other shown series at the x of point (eIdx, di); within px pixels in y (or
  // at any y when px is null)
  function ecNear(r, eIdx, di, px) {
    var m = r.model, me = null, out = [];
    m.sers.forEach(function (s) { if (s.eIdx === eIdx) { s.items.forEach(function (it) { if (it.di === di) { me = it; } }); } });
    if (!me || !isNum(me.x)) { return out; }
    var at = null;
    try { at = r.inst.convertToPixel({seriesIndex: eIdx}, [me.x, me.y]); } catch (err) { at = null; }
    m.sers.forEach(function (s) {
      if (s.eIdx === eIdx) { return; }
      s.items.forEach(function (it) {
        if (it.x !== me.x || !it.tip) { return; }
        if (px !== null && at) {
          var b = null; try { b = r.inst.convertToPixel({seriesIndex: s.eIdx}, [it.x, it.y]); } catch (err) { b = null; }
          if (!b || Math.abs(b[1] - at[1]) > px) { return; }
        }
        out.push(it.tip);
      });
    });
    return out;
  }

  // ------------------------------------------------------------------ drawing, lazily, and the registry
  function ecSel(id) { return '.ecchart[data-chart-id="' + String(id).replace(/["\\]/g, '\\$&') + '"]'; }
  function ecMount(root) {
    root = root || app;
    if (!ecLib()) { ecMissingLine(root); return; }
    var els = root.querySelectorAll('.ecchart[data-chart-id]');
    if (!els.length) { return; }
    if (!EC.io && window.IntersectionObserver) {
      EC.io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { EC.io.unobserve(en.target); ecDraw(en.target.getAttribute('data-chart-id')); } });
      }, {rootMargin: '400px 0px'});
    }
    for (var i = 0; i < els.length; i++) {
      var id = els[i].getAttribute('data-chart-id');
      if (EC.reg[id]) { continue; }
      if (EC.io) { EC.io.observe(els[i]); } else { ecDraw(id); }
    }
  }
  function ecMissingLine(root) {
    var res = (root.closest && root.closest('.result')) || root.querySelector('.result');
    if (!res || res.querySelector('.ecmissing') || !res.querySelector('.ecnone, [data-ec-cardlist]')) { return; }
    var p = document.createElement('p'); p.className = 'ecmissing'; p.setAttribute('role', 'note'); p.textContent = EC_MISSING;
    var bar = res.querySelector('.resbar');
    if (bar && bar.parentNode === res) { res.insertBefore(p, bar.nextSibling); } else { res.insertBefore(p, res.firstChild); }
  }
  function ecCtx(r) {
    return {T: ecTheme(), w: r.w, h: r.h, zoom: r.box.o.fixedZoom || S.ix.zoom[r.id] || null, strip: r.box.o.shape === 'width' && !r.box.o.printOnly ? ecStripGeom(r.el, r.w) : null};   // a print-only chart sits beside the drawing, not under it
  }
  // the hand-drawn strip drawing of the result: where its barrel starts and ends, in pixels from
  // the left and the right of a chart box (null where there is no drawing, or it does not fit)
  function ecStripSvg(el) { return ((el && el.closest('.result')) || app).querySelector('svg[data-barrel]'); }
  function ecStripGeom(el, w) {
    var sv = ecStripSvg(el);
    if (!sv || !el.getClientRects().length) { return null; }
    var rs = sv.getBoundingClientRect(), re = el.getBoundingClientRect(), vb = sv.viewBox && sv.viewBox.baseVal;
    if (!rs.width || !re.width || !vb || !vb.width) { return null; }
    var k = rs.width / vb.width, ml = Number(sv.getAttribute('data-ml')), sx = Number(sv.getAttribute('data-sx')), barrel = Number(sv.getAttribute('data-barrel'));
    var left = rs.left + ml * k - re.left, right = re.right - (rs.left + (ml + barrel * sx) * k);
    // the drawing's own map of mm from the strip edge to pixels of this box: px = a + b * mm
    var edge = Number(sv.getAttribute('data-edge')), b = sx * k / 1000, a = rs.left - re.left + (ml + edge * sx) * k;
    // (a chart narrower than the drawing, a card inside a card: the barrel's ends may lie outside
    // the chart box; the strip's edges are what must meet)
    if (w - left - right < 120) { return null; }
    return {left: left, right: right, a: a, b: b, ppm: sx / 1000};   // ppm: the drawing's own units per mm (its ruler's step)
  }
  function ecDraw(id, force) {
    var box = EC.box[id], el = document.querySelector(ecSel(id)), lib = ecLib();
    if (!box || !el || !lib || (EC.reg[id] && !force)) { return EC.reg[id] || null; }
    try {
      var w = el.clientWidth || Math.max(280, (el.closest('.card') || app).clientWidth - 34) || ecW0();
      var h = ecHeight(box, w);
      el.style.height = h + 'px';
      var inst = lib.init(el, null, el.clientWidth ? {renderer: 'svg'} : {renderer: 'svg', width: w, height: h});
      var r = EC.reg[id] = {id: id, box: box, el: el, inst: inst, w: w, h: h, cur: null, sized: !!el.clientWidth};
      ecSet(r);
      ecEvents(r);
      el.setAttribute('data-ec', 'drawn');
      return r;
    } catch (err) {
      ecFailed(id, el, err);
      return null;
    }
  }
  function ecSet(r) {
    r.model = ecOption(r.box, ecCtx(r));
    r.inst.setOption(r.model.option, true);
    m3dsChart(r);                          // issue 97: the time marker of a coil played on the model
  }
  // a chart that throws while it is drawn shows its list (package 5's part guard)
  function ecFailed(id, el, err) {
    reportError('part', err, {part: 'chart ' + id});
    var reg = EC.reg[id]; if (reg) { try { reg.inst.dispose(); } catch (e2) { /* gone */ } delete EC.reg[id]; }
    var fig = el.closest('.ecfig') || el.parentNode, note = document.createElement('p');
    note.className = 'small soft ecfail'; note.textContent = 'This chart could not be drawn; here it is as a list.';
    el.parentNode.replaceChild(note, el);
    var list = fig.querySelector('.eclist') || (fig.closest('.card') && fig.closest('.card').querySelector('[data-ec-cardlist]'));
    if (list) { list.open = true; }
    fig.querySelectorAll('.ecbar, .ectools, .ecread').forEach(function (x) { x.remove(); });
  }
  function ecDisposeAll() {
    Object.keys(EC.reg).forEach(function (id) { try { EC.reg[id].inst.dispose(); } catch (err) { /* gone */ } });
    EC.reg = {}; EC.box = {}; EC.rows = {};
    if (EC.io) { EC.io.disconnect(); }
  }
  // instances whose box left the page (a part of the page drawn again) are let go
  function ecSweep() {
    Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (!document.contains(r.el)) { try { r.inst.dispose(); } catch (err) { /* gone */ } delete EC.reg[id]; } });
  }
  function ecResizeAll() {
    Object.keys(EC.reg).forEach(function (id) {
      var r = EC.reg[id], w = r.el.clientWidth;
      if (!w || (w === r.w && r.sized)) { return; }
      r.w = w; r.h = ecHeight(r.box, w); r.el.style.height = r.h + 'px'; r.sized = true;
      r.inst.resize({width: w, height: r.h}); ecSet(r);
    });
  }
  window.addEventListener('resize', function () { clearTimeout(EC.rt); EC.rt = setTimeout(ecResizeAll, 120); });
  // a fold that opens: its charts take their real width
  document.addEventListener('toggle', function (e) { if (e.target.open && e.target.querySelector && e.target.querySelector('.ecchart')) { ecResizeAll(); ecMount(e.target); } }, true);
  // the other colour scheme: every chart gets the other colours
  if (window.matchMedia) {
    var ecMq = window.matchMedia('(prefers-color-scheme: dark)');
    var ecRetheme = function () { Object.keys(EC.reg).forEach(function (id) { ecSet(EC.reg[id]); }); };
    if (ecMq.addEventListener) { ecMq.addEventListener('change', ecRetheme); } else if (ecMq.addListener) { ecMq.addListener(ecRetheme); }
  }

  // ------------------------------------------------------------------ pointer, read-out and the shared read-out
  function ecEvents(r) {
    r.inst.on('mouseover', function (p) {
      if (p.componentType !== 'series' || !p.data || !p.data.tip) { return; }
      var it = ecItemOf(r, p.seriesIndex, p.dataIndex);
      if (it) { ecLinkRows(r, it.s, it.it, true); ecGroupPointer(r, it.it.x); }
    });
    r.inst.on('mouseout', function () { ecLinkRows(r, null, null, false); ecGroupPointer(r, null); });
    r.inst.on('click', function (p) {
      if (p.componentType !== 'series' || !p.data || !p.data.pid || !r.box.o.pass) { return; }
      ecPinFromChart(p.data.pid);
    });
    if (r.box.desc.x_kind === 'time') { ecPan(r); }
    if (r.box.o.shape === 'width') {
      // pointing anywhere over a width chart: a line at that width on the strip drawing and the
      // pointer line on the other width charts
      var zr = r.inst.getZr();
      zr.on('mousemove', function (e) {
        var at = [e.offsetX, e.offsetY];
        if (!r.inst.containPixel({gridIndex: 0}, at)) { ecStripLine(null); return; }
        var v = r.inst.convertFromPixel({xAxisIndex: 0}, at[0]);
        ecStripLine(v); ecGroupPointer(r, v);
      });
      zr.on('globalout', function () { ecStripLine(null); ecGroupPointer(r, null); });
    }
  }
  // a vertical line on the hand-drawn strip drawing at mm from the strip edge (null: none)
  function ecStripLine(mm) {
    var sv = ecStripSvg(app);
    if (!sv) { return; }
    var old = sv.querySelector('line.ecwline'); if (old) { old.remove(); }
    if (mm === null || !isNum(mm)) { return; }
    var x = Number(sv.getAttribute('data-ml')) + (Number(sv.getAttribute('data-edge')) + mm / 1000) * Number(sv.getAttribute('data-sx'));
    var ln = document.createElementNS(sv.namespaceURI, 'line');
    ln.setAttribute('class', 'ecwline'); ln.setAttribute('x1', x.toFixed(1)); ln.setAttribute('x2', x.toFixed(1));
    ln.setAttribute('y1', '0'); ln.setAttribute('y2', String(sv.viewBox.baseVal.height)); ln.setAttribute('data-mm', String(mm));
    sv.appendChild(ln);
  }
  // pointing at the strip drawing of a result: the pointer line at that width on every width chart
  document.addEventListener('pointermove', function (e) {
    var sv = e.target.closest && e.target.closest('.result svg[data-barrel]');
    if (!sv || !Object.keys(EC.reg).some(function (id) { return EC.reg[id].box.o.group === 'width'; })) { return; }
    var rc = sv.getBoundingClientRect(), vb = sv.viewBox.baseVal, xv = (e.clientX - rc.left) / rc.width * vb.width;
    var mm = ((xv - Number(sv.getAttribute('data-ml'))) / Number(sv.getAttribute('data-sx')) - Number(sv.getAttribute('data-edge'))) * 1000;
    Object.keys(EC.reg).forEach(function (id) { var o = EC.reg[id]; if (o.box.o.group === 'width') { ecPointerAt(o, mm); } });
  });
  document.addEventListener('pointerout', function (e) {
    var sv = e.target.closest && e.target.closest('.result svg[data-barrel]');
    if (sv && !(e.relatedTarget && sv.contains(e.relatedTarget))) { Object.keys(EC.reg).forEach(function (id) { var o = EC.reg[id]; if (o.box.o.group === 'width') { ecPointerAt(o, null); } }); }
  });
  // a drag on desktop moves the window in time (when zoomed in); a touch scrolls the page
  function ecPan(r) {
    var zr = r.inst.getZr(), drag = null;
    zr.on('mousedown', function (e) {
      var z = S.ix.zoom[r.id], ev = e.event || {};
      if (!z || ev.pointerType === 'touch' || (ev.button !== undefined && ev.button !== 0)) { return; }
      drag = {x: e.offsetX, z: {from: z.from, to: z.to}};
    });
    zr.on('mousemove', function (e) {
      if (!drag) { return; }
      var d = r.box.desc, lo = d.x_axis.min || 0, hi = d.x_axis.max, span = drag.z.to - drag.z.from;
      var dt = -(e.offsetX - drag.x) * span / (r.model.plotW || 1), a = Math.max(lo, Math.min(hi - span, drag.z.from + dt));
      S.ix.zoom[r.id] = {from: a, to: a + span};
      r.inst.setOption({dataZoom: [{startValue: a, endValue: a + span}]});
    });
    var stop = function () { if (drag) { drag = null; ecSet(r); ecZoomPressed(r); } };
    zr.on('mouseup', stop); zr.on('globalout', stop);
  }
  function ecItemOf(r, eIdx, di) {
    var out = null;
    r.model.sers.forEach(function (s) { if (s.eIdx === eIdx) { s.items.forEach(function (it, k) { if (it.di === di) { out = {s: s, it: it, k: k}; } }); } });
    return out;
  }
  // the charts of one group (the time charts of a pass of "Along the coil") show a vertical line
  // at the same time when one is pointed at (linked by the axis value, never by point number)
  function ecGroupPointer(r, x) {
    var g = r.box.o.group;
    if (!g) { return; }
    Object.keys(EC.reg).forEach(function (id) {
      var o = EC.reg[id];
      if (o === r || o.box.o.group !== g) { return; }
      ecPointerAt(o, x);
    });
    if (g === 'width') { ecStripLine(x); }
  }
  function ecPointerAt(o, x) {
    if (x === null) { o.inst.dispatchAction({type: 'updateAxisPointer', currTrigger: 'leave'}); return; }
    try {
      var gp = o.inst.convertToPixel({xAxisIndex: 0}, x), gr = o.model.grid0;
      o.inst.dispatchAction({type: 'updateAxisPointer', currTrigger: 'mousemove', x: gp, y: gr.top + 4});
    } catch (err) { /* not drawn yet */ }
  }
  function ecReadout(r, s, it) {
    var out = document.getElementById('ecr-' + r.id);
    var words = [it.tip].concat(ecNear(r, s.eIdx, it.di, null));
    if (r.box.desc.x_kind === 'time' && isNum(it.x)) {
      (r.box.desc.phases || []).forEach(function (ph) { if (ph.start <= it.x && it.x <= ph.end) { words.push('phase: ' + ph.name); } });
    }
    if (out) { out.textContent = words.join(' · '); } else { announce(words.join('. ')); }
  }
  function ecShow(r, sIdx, k) {
    var s = r.model.sers[sIdx], it = s && s.items[k];
    if (!it) { return; }
    if (r.cur) { r.inst.dispatchAction({type: 'downplay', seriesIndex: r.model.sers[r.cur.s] ? r.model.sers[r.cur.s].eIdx : s.eIdx}); }
    r.cur = {s: sIdx, k: k};
    r.inst.dispatchAction({type: 'highlight', seriesIndex: s.eIdx, dataIndex: it.di});
    r.inst.dispatchAction({type: 'showTip', seriesIndex: s.eIdx, dataIndex: it.di});
    ecReadout(r, s, it);
    ecLinkRows(r, s, it, true);
    ecGroupPointer(r, it.x);
  }
  function ecLeave(r) {
    if (!r.cur) { return false; }
    var s = r.model.sers[r.cur.s];
    if (s) { r.inst.dispatchAction({type: 'downplay', seriesIndex: s.eIdx}); }
    r.inst.dispatchAction({type: 'hideTip'});
    r.cur = null;
    var out = document.getElementById('ecr-' + r.id); if (out) { out.textContent = ''; }
    ecLinkRows(r, null, null, false); ecGroupPointer(r, null);
    return true;
  }
  document.addEventListener('keydown', function (e) {
    var el = e.target;
    if (!(el.classList && el.classList.contains('ecchart'))) { return; }
    var r = EC.reg[el.getAttribute('data-chart-id')] || ecDraw(el.getAttribute('data-chart-id'));
    if (!r || !r.model) { return; }
    var sers = r.model.sers.filter(function (s) { return s.items.length; }), key = e.key;
    if (!sers.length) { return; }
    var cur = r.cur && r.model.sers[r.cur.s] && r.model.sers[r.cur.s].items.length ? r.cur : null;
    var si = cur ? r.model.sers.indexOf(r.model.sers[cur.s]) : r.model.sers.indexOf(sers[0]), k = cur ? cur.k : -1;
    var list = r.model.sers[si].items;
    if (key === 'ArrowRight' || key === 'ArrowLeft') { k = cur ? Math.max(0, Math.min(list.length - 1, k + (key === 'ArrowRight' ? 1 : -1))) : 0; }
    else if (key === 'Home') { k = 0; } else if (key === 'End') { k = list.length - 1; }
    else if (key === 'ArrowUp' || key === 'ArrowDown') {
      var order = sers.map(function (s) { return r.model.sers.indexOf(s); }), at = order.indexOf(si), nx = order[Math.max(0, Math.min(order.length - 1, at + (key === 'ArrowDown' ? 1 : -1)))];
      var x = cur ? list[k].x : null, best = 0, bd = Infinity;
      r.model.sers[nx].items.forEach(function (it, j) { var dd = x === null || !isNum(x) || !isNum(it.x) ? j : Math.abs(it.x - x); if (dd < bd) { bd = dd; best = j; } });
      si = nx; k = best;
    } else if ((key === 'Enter' || key === ' ') && cur && r.box.o.pass) {
      var pid = list[k].pid; if (pid) { ecPinFromChart(pid); } e.preventDefault(); return;
    } else if (key === 'Escape') {
      if (ecLeave(r)) { e.preventDefault(); e.stopPropagation(); return; }
      if (S.ix.pass && r.box.o.pass) { ecUnpin(); e.preventDefault(); e.stopPropagation(); }
      return;
    } else { return; }
    e.preventDefault();
    ecShow(r, si, k);
  });
  document.addEventListener('focusout', function (e) {
    var el = e.target;
    if (el.classList && el.classList.contains('ecchart')) { var r = EC.reg[el.getAttribute('data-chart-id')]; if (r) { r.inst.dispatchAction({type: 'hideTip'}); } }
  });

  // ------------------------------------------------------------------ the layer's buttons
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-ec]');
    if (!b) { return; }
    var act = b.getAttribute('data-ec'), id = b.getAttribute('data-ec-id'), v = b.getAttribute('data-ec-v'), r = EC.reg[id] || ecDraw(id);
    e.preventDefault();
    if (act === 'ser') {
      var h = S.ix.hidden[id] = S.ix.hidden[id] || {};
      h[v] = !h[v];
      b.setAttribute('aria-pressed', h[v] ? 'false' : 'true'); b.classList.toggle('off', !!h[v]);
      if (r) { ecLeave(r); ecSet(r); }
      announce((b.textContent || v) + (h[v] ? ': hidden.' : ': shown.'));
    } else if (act === 'zoom' && r) {
      ecZoom(r, v);
    } else if (act === 'unpin') {
      ecUnpin();
    } else if (act === 'save' && r) {
      if (v === 'png') { ecPng(r, b); } else if (v === 'svg') { ecSaveBlob(fileStem(id) + '.svg', new Blob([r.inst.renderToSVGString()], {type: 'image/svg+xml'})); markDone(b, 'Saved'); announce('Saved the chart as a drawing (SVG).'); }
      else { ecCsv(r, b); }
    }
  });
  function ecZoom(r, v) {
    var d = r.box.desc, lo = d.x_axis.min || 0, hi = d.x_axis.max, z = S.ix.zoom[r.id] || {from: lo, to: hi}, span = z.to - z.from, mid = (z.from + z.to) / 2;
    if (v === 'all') { z = null; }
    else if (v === 'in') { z = {from: mid - span / 4, to: mid + span / 4}; }
    else if (v === 'out') { z = {from: Math.max(lo, mid - span), to: Math.min(hi, mid + span)}; if (z.from <= lo && z.to >= hi) { z = null; } }
    else if (v.indexOf('preset:') === 0) { var p = ecPresets(r.box).filter(function (x) { return x.id === v.slice(7); })[0]; if (p) { z = {from: p.from, to: p.to, preset: p.id}; } }
    S.ix.zoom[r.id] = z;
    ecLeave(r); ecSet(r); ecZoomPressed(r);
    announce(z ? 'Shown: ' + sig(z.from, 4) + ' to ' + sig(z.to, 4) + ' s.' : 'Shown: the whole coil.');
  }
  function ecZoomPressed(r) {
    var z = S.ix.zoom[r.id], fig = r.el.closest('.ecfig');
    if (!fig) { return; }
    fig.querySelectorAll('.ecz').forEach(function (b) {
      var v = b.getAttribute('data-ec-v'), on = v === 'all' ? !z : v.indexOf('preset:') === 0 ? !!z && z.preset === v.slice(7) : false;
      if (v === 'all' || v.indexOf('preset:') === 0) { b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.classList.toggle('on', on); }
    });
  }
  // export: the drawing as it is (SVG), a picture at twice its size on the theme's background
  // (PNG), or the description's points (CSV, the rules of package 9)
  function ecSaveBlob(name, blob) {
    var a = document.createElement('a'), url = URL.createObjectURL(blob);
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function ecPng(r, btn) {
    var svg = r.inst.renderToSVGString(), img = new Image(), T = ecTheme();
    img.onload = function () {
      var c = document.createElement('canvas'); c.width = r.w * 2; c.height = r.h * 2;
      var g = c.getContext('2d'); g.fillStyle = T.card || '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { if (b) { ecSaveBlob(fileStem(r.id) + '.png', b); markDone(btn, 'Saved'); announce('Saved the chart as a picture (PNG).'); } }, 'image/png');
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  }
  function ecCsv(r, btn) {
    var box = r.box, descs = box.o.shape === 'multiples' ? box.desc : [box.desc], rows = [];
    var d0 = descs[0], xw = ecAxisWords(d0.x_axis) || 'x', yw = box.o.shape === 'multiples' ? 'Value' : ecAxisWords(d0.y_axis || d0.y_axis_desc) || 'y';
    descs.forEach(function (d) {
      var b2 = {desc: d, o: box.o};
      d.series.forEach(function (s) {
        ecPts(b2, s).forEach(function (q) {
          rows.push([box.o.shape === 'multiples' ? ecAxisWords(d.y_axis) : s.label, q.x, q.y, q.pass_id || '', q.tip || '']);
        });
      });
    });
    csvSave('chart:' + r.id, r.id, ['Line', xw, yw, 'Pass id', 'Tooltip'], rows, btn);
  }

  // ------------------------------------------------------------------ the pinned pass, across charts and tables
  function ecPinFromChart(pid) {
    var v = S.summary && S.summary.setup_view, inT1 = v && v.passes && ctrlOn('limits', 'pin_pass') && passOfId(v, pid);
    if (inT1) { pinPass(v, pid, true); tableRedraw('limits', null); } else { S.ix.pass = S.ix.pass === pid ? null : pid; announce(S.ix.pass ? 'Pass ' + pid + ' pinned.' : 'No pass pinned.'); }
    ixPassChanged();
  }
  function ecUnpin() {
    if (!S.ix.pass) { return; }
    S.ix.pass = null; announce('No pass pinned.');
    if (document.querySelector('[data-table="limits"]')) { tableRedraw('limits', null); }
    ixPassChanged();
  }
  // every chart with passes marks the pinned pass, the proposed passes' rows (T7) mark theirs
  function ixPassChanged() {
    Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (r.box.o.pass) { ecLeave(r); ecSet(r); } });
    document.querySelectorAll('[data-ec-pin]').forEach(function (p) { var b = EC.box[p.getAttribute('data-ec-pin')]; if (b) { p.innerHTML = ecPinLine(b); } });
    document.querySelectorAll('tr[data-pass-id]').forEach(function (tr) { tr.classList.toggle('pinned', !!S.ix.pass && tr.getAttribute('data-pass-id') === S.ix.pass); });
  }

  // ------------------------------------------------------------------ table rows and chart points mark each other (T4, T7)
  function ecRegisterRows(t) { if (t && t.id && t.chart_points) { EC.rows[t.id] = {cp: t.chart_points, ids: (t.items || []).map(function (it) { return it.id; })}; } }
  // the chart points a row is: [{r, s (series of the model), it}]
  function ecPointsOfRow(tr) {
    var dp = tr.getAttribute('data-point') || '', cut = dp.indexOf(':'), tid = dp.slice(0, cut), iid = dp.slice(cut + 1), out = [];
    var pid = tr.getAttribute('data-pass-id');
    if (pid) {
      Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (r.box.o.shape !== 'recipe') { return; } r.model.sers.forEach(function (s) { s.items.forEach(function (it) { if (it.pid === pid && s.sid === 'proposal') { out.push({r: r, s: s, it: it}); } }); }); });
      return out;
    }
    var reg = EC.rows[tid];
    if (!reg) { return out; }
    var cp = reg.cp;
    if (cp.chart_id) {
      var r = EC.reg[cp.chart_id];
      if (r) { r.model.sers.forEach(function (s) { if (s.sid === cp.series) { s.items.forEach(function (it) { if (it.di === Number(iid)) { out.push({r: r, s: s, it: it}); } }); } }); }
    } else if (cp.chart_ids) {
      var i = reg.ids.indexOf(iid), end = iid.split(':')[0], r2 = EC.reg[cp.chart_ids[end]], x = cp.x[i];
      if (r2 && isNum(x)) { r2.model.sers.forEach(function (s) { s.items.forEach(function (it) { if (it.x === x) { out.push({r: r2, s: s, it: it}); } }); }); }
    }
    return out;
  }
  function ecRowsOfPoint(r, s, it) {
    var out = [];
    if (r.box.o.shape === 'recipe' && it.pid) { return Array.prototype.slice.call(document.querySelectorAll('tr[data-pass-id="' + it.pid.replace(/["\\]/g, '') + '"]')); }
    Object.keys(EC.rows).forEach(function (tid) {
      var reg = EC.rows[tid], cp = reg.cp;
      if (cp.chart_id === r.id && cp.series === s.sid) { out.push('tr[data-point="' + tid + ':' + it.di + '"]'); }
      if (cp.chart_ids) { reg.ids.forEach(function (iid, i) { if (cp.chart_ids[iid.split(':')[0]] === r.id && cp.x[i] === it.x) { out.push('tr[data-point="' + tid + ':' + iid + '"]'); } }); }
    });
    return out.length ? Array.prototype.slice.call(document.querySelectorAll(out.join(','))) : [];
  }
  function ecLinkRows(r, s, it, on) {
    document.querySelectorAll('tr.ecmark').forEach(function (tr) { tr.classList.remove('ecmark'); });
    if (on && s && it) { ecRowsOfPoint(r, s, it).forEach(function (tr) { tr.classList.add('ecmark'); }); }
  }
  function ecRowMark(tr, on) {
    ecPointsOfRow(tr).forEach(function (p, j) {
      if (on) {
        p.r.inst.dispatchAction({type: 'highlight', seriesIndex: p.s.eIdx, dataIndex: p.it.di});
        if (!j) { p.r.inst.dispatchAction({type: 'showTip', seriesIndex: p.s.eIdx, dataIndex: p.it.di}); }
      } else {
        p.r.inst.dispatchAction({type: 'downplay', seriesIndex: p.s.eIdx, dataIndex: p.it.di});
        p.r.inst.dispatchAction({type: 'hideTip'});
      }
    });
    tr.classList.toggle('ecmark', !!on && ecPointsOfRow(tr).length > 0);
  }
  ['pointerover', 'focusin'].forEach(function (ev) {
    document.addEventListener(ev, function (e) { var tr = e.target.closest && e.target.closest('tr[data-point]'); if (tr) { ecRowMark(tr, true); } });
  });
  ['pointerout', 'focusout'].forEach(function (ev) {
    document.addEventListener(ev, function (e) { var tr = e.target.closest && e.target.closest('tr[data-point]'); if (tr && !(e.relatedTarget && tr.contains(e.relatedTarget))) { ecRowMark(tr, false); } });
  });

  // ------------------------------------------------------------------ print: every chart drawn, as vectors, without the layer's controls
  window.addEventListener('beforeprint', function () {
    Object.keys(EC.box).forEach(function (id) { if (!EC.reg[id]) { ecDraw(id); } });
    Object.keys(EC.reg).forEach(function (id) {
      var r = EC.reg[id], svg = r.el.querySelector('svg');
      r.inst.dispatchAction({type: 'hideTip'});
      if (svg && !svg.getAttribute('viewBox')) { svg.setAttribute('viewBox', '0 0 ' + svg.getAttribute('width') + ' ' + svg.getAttribute('height')); svg.setAttribute('data-ec-print', '1'); }
    });
  });
  window.addEventListener('afterprint', function () {
    document.querySelectorAll('svg[data-ec-print]').forEach(function (s) { s.removeAttribute('viewBox'); s.removeAttribute('data-ec-print'); });
  });

  // ------------------------------------------------------------------ the families
  // "Along the coil": the speed timeline (zoom presets: today's magnified start and end), the
  // crown and bending chart per friction end (the roll crown on a second axis), the tail chart
  function ecAlong(desc, shape, group) {
    var o = {fam: 'along_coil', shape: shape, group: group, whole: 'Whole coil', refKey: shape === 'crown' && ecW0() < 600};
    if (shape === 'timeline') { o.label = desc.description; }
    return ecBox(desc, o);
  }
  function ecRecipe(desc, binds) {
    var w = ecW0(), n = Math.max.apply(null, desc.series.map(function (s) { return ecPts({desc: desc}, s).length; })) || 1;
    var step = (w - 58 - 150) / (n + 0.6);
    var o = {fam: 'recipe', shape: 'recipe', pass: true, xmin: 0, stepLabels: step >= 118 && w >= 600 ? Math.floor(step - 14) : 0, extra: step >= 118 && w >= 600 ? '' : binds};
    return ecBox(desc, o);
  }
  function ecGauge(list) {
    if (!list || !list.length) { return ecNoChart(); }
    var readings = '<ul class="small soft ecreadings">' + list.map(function (d) { return '<li><b>' + esc(d.y_axis.title) + '</b>: ' + esc(d.description.split('. ').slice(1).join('. ')) + '</li>'; }).join('') + '</ul>';
    var lead = list.map(function (d) { return d.description; }).join(' ');
    var desc = list.slice();
    desc.chart_id = 'gauge'; desc.series = [];
    return (ecBox(desc, {id: 'gauge', fam: 'pass_views', shape: 'multiples', pass: true, label: lead, list: false, extra: readings + ecMultiList(list)}));
  }
  function ecMultiList(list) {
    return '<details class="more eclist"' + (ecLib() ? '' : ' open') + ' data-eclist="gauge"><summary>The charts as a list</summary>' + list.map(function (d) {
      var ta = d.text_alternative || {};
      return '<p class="small"><b>' + esc(ta.lead || d.y_axis.title) + '</b></p><ul class="small">' + d.series[0].points.map(function (q) { return '<li>' + esc(q.tip) + '</li>'; }).join('') + (ta.lines || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
    }).join('') + '</details>';
  }
  function ecTemperature(desc) {
    if (!desc) { return ecNoChart(); }
    return ecBox(desc, {fam: 'pass_views', shape: 'temperature', pass: true, refKey: true});
  }
  // a card chart (types EC_CARD_TYPES): the card keeps its own "chart as a list"
  function ecCard(card) {
    var d = card.chart_description, c = card.chart;
    if (!d || !ecCardMoved(c)) { return ecNoChart(); }
    var shape = ecCardShape(c);
    var pass = d.series.some(function (s) { return ecPts({desc: d, o: {}}, s).some(function (q) { return q.pass_id; }); });
    // a width chart names its limit lines in the key (the barrel's end is where its bars run)
    return (ecBox(d, {fam: 'cards', shape: shape, src: c, list: false, pass: pass, label: d.description, group: shape === 'width' ? 'width' : null, whole: 'Whole time', refKey: shape === 'width'}));
  }
  function ecCardShape(c) {
    return c.type === 'loads' ? 'loads' : c.type === 'cycle' ? 'cycle' : EC_WIDTH_TYPES.indexOf(c.type) >= 0 ? 'width' : c.type === 'step_response' ? 'step' : c.type === 'valve_map' ? 'valves' : 'rows';
  }
  // a card's chart on the printed page only (the print blocks of the result): drawn when the
  // page is printed, without controls
  function ecPrintChart(card) {
    var d = card && card.chart_description, c = card && card.chart;
    if (!d || !ecCardMoved(c) || !ecLib()) { return ''; }
    var id = d.chart_id + '~print', box = {id: id, desc: d, o: {id: id, fam: 'cards', shape: ecCardShape(c), src: c, list: false, label: d.description, printOnly: true, refKey: ecCardShape(c) === 'width'}};   // the print heading names the dashed lines
    EC.box[id] = box;
    // paper has no series buttons: the same marks as a plain key, where there is more than one line
    var items = ecKeyItems(box), key = items.length > 1 ? '<ul class="eckey">' + items.map(function (k) { return '<li>' + ecKeyGlyph(k.mark) + esc(k.label) + '</li>'; }).join('') + '</ul>' : '';
    return key + '<div class="ecchart" data-chart-id="' + esc(id) + '" role="img" aria-label="' + esc(d.description || '') + '" style="height:' + ecHeight(box, ecW0()) + 'px"></div>';
  }
  // ------------------------------------------------------------------ thin gauges (SPEC29 package 18)
  // The set-up result's thin-gauge lines (the model row: the floor and roll-gap line, the force
  // records, the fold "At two friction values"), the gauge-noise line of the thickness row, the
  // part "The doubled pass, estimated as one strip of twice the gauge", the recipe's doubled
  // row and pinhole lines, and the spray coefficient's reference bands. Every word and number
  // comes from band_plain (R4): nothing is scaled, rounded or compared here.
  function thinPairHtml(pr, key) {
    if (!pr) { return ''; }
    var open = S.openMore && S.openMore[key];
    var head = ['Friction', 'Roll force', 'Model', 'Mark'];
    var rows = pr.rows.map(function (r) {
      return '<tr class="' + (r.is_case ? 'tcase' : '') + '"><td data-label="' + esc(head[0]) + '"><span class="mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + esc(r.friction) + '</span> <span class="small soft">' + esc(r.role_words) + '</span></td>' +
        '<td data-label="' + esc(head[1]) + '">' + esc(r.force) + '</td><td data-label="' + esc(head[2]) + '">' + esc(r.model || r.reason) + '</td>' +
        '<td data-label="' + esc(head[3]) + '">' + chip(r.kind, r.mark) + '</td></tr>';
    }).join('');
    return '<details class="tpair" data-more="' + esc(key) + '"' + (open ? ' open' : '') + '><summary>' + esc(pr.title) + '</summary>' +
      '<p class="small">' + esc(pr.lead) + '</p>' +
      '<div class="actabw"><table class="actab tpairtab"><thead><tr>' + head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' + rows + '</tbody></table></div>' +
      (pr.conclusion ? '<p class="tconc">' + esc(pr.conclusion) + '</p>' : '') +
      (pr.not_used ? '<p class="small">' + chip('not_assessed', 'not used') + ' ' + esc(pr.not_used.charAt(0).toUpperCase() + pr.not_used.slice(1)) + '.</p>' : '') +
      (pr.stone ? '<p class="small soft">' + esc(pr.stone.text) + '</p>' : '') + '</details>';
  }
  // the lines of the model row: one short line (floor, roll-gap source, not used), the force
  // records line, and the friction fold of a thin pass
  function thinRowHtml(t, pid) {
    if (!t || !(t.line || t.records || t.pair)) { return ''; }
    return '<div class="thin">' + (t.line ? '<p class="tl1">' + esc(t.line) + '</p>' : '') +
      (t.records ? '<p class="tl2">' + esc(t.records.text) + '</p>' : '') + thinPairHtml(t.pair, 'tpair:' + (pid || '')) + '</div>';
  }
  function noiseHtml(n) { return n ? '<p class="noise small">' + esc(n.text) + '</p>' : ''; }
  // a pass whose model row or thickness row is folded into "cannot say": its lines on the pass
  function thinApartHtml(p) {
    var h = '';
    if (p.thin_apart) { h += '<h4 class="grp">Roll-gap model and gauge floor</h4>' + thinRowHtml(p.thin_apart, p.pass_id); }
    if (p.noise_apart) { h += '<h4 class="grp">The gauge</h4>' + noiseHtml(p.noise_apart); }
    return h;
  }

  // ------------------------------------------------------------------ the doubled pass, an estimate
  function doubledCard(v) {
    var d = v.doubled_part;
    if (!d) { return ''; }
    var h = '<section class="card setup-card doubled" id="setup-doubled"><h2>' + esc(d.title) + '</h2>';
    if (d.failed) { return h + '<p>' + esc(d.lead) + '</p></section>'; }
    h += '<p class="dgauges"><b>' + esc(d.short) + '</b> ' + esc(d.gauges) + '</p>';
    h += '<p class="banner">' + esc(d.lead.replace(/an estimate\.$/, '')) + '<span class="mark" tabindex="0" data-tip="' + esc(d.tip) + '">an estimate</span>.</p>';
    if (d.table) { h += acTable(d.table); }
    if (d.line) { h += '<p class="tl1">' + esc(d.line) + '</p>'; }
    if (d.friction_range) { h += '<p class="small">' + esc(d.friction_range) + '</p>'; }
    // a result stored before the double pass was computed on its own has no checks
    var c = d.checks;
    if (c) {
      h += '<h3 class="grp">' + esc(c.title) + '</h3>';
      if (c.reason) { h += '<p class="small">' + esc(c.reason) + '</p>'; }
      if (c.closest) { h += '<p class="tl1">' + esc(c.closest) + '</p>'; }
      if (c.rows.length) { h += '<ul class="srows">' + c.rows.map(function (r) { return rowHtml(r); }).join('') + '</ul>'; }
      h += cannotSayHtml(c.cannot_say, 'The tool cannot say more on the double pass about:');
      if (c.notes.length) { h += '<details class="more"><summary>How these checks read the two sheets</summary><ul class="small">' + c.notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    }
    // issue 88, family 5: at most two lines above the table; the floor and the records under it
    if (d.floor || d.records) { h += '<details class="more"><summary>Gauge floor and force records</summary>' + (d.floor ? '<p class="small">' + esc(d.floor) + '</p>' : '') + (d.records ? (d.records.lines || [d.records.text]).map(function (x) { return '<p class="small">' + esc(x) + '</p>'; }).join('') : '') + '</details>'; }
    if (d.rules.length) {
      var out = d.rules.some(function (r) { return r.kind === 'outside'; });
      var open = (S.openMore && S.openMore.drules) || (out && !(S.openMore && S.openMore.drules === false));
      h += '<details class="more drules" data-more="drules"' + (open ? ' open' : '') + '><summary>' + esc(d.rules_line || 'Published practice of the doubled pass') + '</summary>' +
        '<p class="small soft">Rules that mark and never block; not counted.</p><ul class="drl">' + d.rules.map(function (r) {
          return '<li>' + chip(r.kind, r.status_words) + ' <b>' + esc(r.name) + '</b>' + (r.parts || [r.text]).map(function (t) { return '<span class="cond">' + esc(t) + '</span>'; }).join('') + (r.needs ? '<span class="cond needin">' + esc(r.needs) + '</span>' : '') + '</li>';
        }).join('') + '</ul>' + (d.rules_where ? '<p class="small soft">' + esc(d.rules_where) + '</p>' : '') + '</details>';
    }
    if (d.sheet.length) { h += '<details class="more"><summary>Per sheet, without a roll gap (' + d.sheet.length + ')</summary><ul class="small">' + d.sheet.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    var more = d.not_built.map(function (t) { return 'Not built here: ' + t + '.'; }).concat(d.flags, d.details);
    if (more.length) { h += '<details class="more"><summary>What the estimate leaves out, in full</summary><ul class="small">' + more.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    return h + '</section>';
  }

  // ------------------------------------------------------------------ the recipe: doubled row, pinholes
  function recipeDoubledHtml(r) {
    if (!r) { return ''; }
    return '<div class="rcdoubled"><p class="acbt">' + esc(r.title) + '</p><p><span class="mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + esc(r.line) + '</span></p>' +
      (r.before ? '<p class="small">' + esc(r.before) + '</p>' : '') + '</div>';
  }
  function pinholesHtml(ph) {
    if (!ph) { return ''; }
    var h = ph.lines.length ? '<ul class="small">' + ph.lines.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '';
    if (ph.context) {
      h += '<div class="ctxblk"><p class="small"><b>' + esc(ph.context.title) + '</b></p><ul class="small soft">' + ph.context.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
    }
    return h;
  }

  // ------------------------------------------------------------------ the spray coefficient's reference bands
  function sprayBandsHtml(sb) {
    if (!sb) { return ''; }
    var open = S.openMore && S.openMore.sbands;
    return '<details class="more sbands" data-more="sbands"' + (open ? ' open' : '') + '><summary>' + esc(sb.title) + '</summary>' +
      '<p class="small">' + esc(sb.basis) + '</p><ul class="sbl">' + sb.bands.map(function (b) {
        return '<li>' + chip(b.kind, b.position) + ' <b>' + esc(b.range) + '</b> <span class="soft">' + esc(b.basis) + '</span><span class="cond">' + esc(b.text) + '</span></li>';
      }).join('') + '</ul>' + (sb.note ? '<p class="small soft">' + esc(sb.note) + '</p>' : '') + '</details>';
  }
  // ------------------------------------------------------------------ typical spray headers (SPEC29 package 19)
  // One link in "Spray header": "Fill in a typical header for a foil mill / a four-high cold
  // mill". It fills only the spray answers band_plain gives for that class (meta.typical_headers,
  // from spray_rows.typical_header) and marks each filled field "typical (literature), not your
  // mill's" until the person changes it. Not a question; outside the counts.
  S.typicalFill = {};
  function typicalHeaderLink() {
    var th = M.typical_headers || [];
    if (!th.length) { return ''; }
    return '<div id="typical-header"><p class="small typlink">Fill in a typical header for ' + th.map(function (t, i) {
      return (i ? ' / ' : '') + '<button type="button" class="btn link" data-typical-header="' + esc(t.id) + '" title="' + esc(t.label + '. ' + t.note) + '">' + esc(t.words) + '</button>';
    }).join('') + ' <span class="soft">(typical values from the literature, not your mill\'s; only the spray answers)</span></p>' +
      (S.typicalInfo ? '<p class="small typinfo" role="status">' + esc(S.typicalInfo) + '</p>' : '') + '</div>';
  }
  function typicalFillLine(q, ctx) {
    var f = ctx && ctx.prefix === 'f' && S.typicalFill ? S.typicalFill[q.id] : null;
    if (!f) { return ''; }
    return '<div class="typical"><span class="badge suggest">' + esc(f.origin) + '</span> ' + esc(f.where ? 'Value ' + f.where + ', from a typical header for ' + f.words + '.' : 'From a typical header for ' + f.words + '.') + '</div>';
  }
  function fillTypicalHeader(id) {
    var t = (M.typical_headers || []).filter(function (x) { return x.id === id; })[0];
    if (!t) { return; }
    var n = 0;
    Object.keys(t.values).forEach(function (k) {
      if (!Q[k]) { return; }
      setVal(k, clone(t.values[k]), Q[k].origin_tracked ? {origin: 'estimated', typical: true} : {typical: true});
      S.typicalFill[k] = {origin: t.origin_words, words: t.words, where: (t.where || {})[k] || ''};
      n += 1;
    });
    S.typicalInfo = 'Filled in ' + n + ' spray answers from a typical header for ' + t.words + ' (' + t.label + '). ' + t.note;
    touch(); scheduleCheck(); render();
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-typical-header]');
    if (b) { e.preventDefault(); fillTypicalHeader(b.dataset.typicalHeader); }
  });
  // ------------------------------------------------------------------ between the passes (SPEC30 package 11)
  // The part "Between the passes" of the set-up result (only with waits entered): one sentence,
  // the step chart of the coil temperature along the route (the ECharts adapter, from the chart
  // description band_plain.between_passes_chart made), one how-to-read line, then the table of
  // passes (T12, its controls from RESULT_CONTROLS) and how it is computed, each under a fold.
  // Every word and number comes from band_plain.between_passes_view.
  function betweenCard(sum) {
    var v = sum.between_passes_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card between" id="between-passes"><h2>' + esc(v.title) + '</h2>' +
      '<p class="takeaway-line">' + esc(v.sentence) + '</p>' + (v.basis ? '<p class="small soft cbasis">' + esc(v.basis) + '</p>' : '') + needsHtml(v.needs);
    if (v.chart) {
      // the how-to-read line right under the chart (before its tools and its list)
      h += '<div class="fig ecwide">' + ecBox(v.chart, {fam: 'between_passes', shape: 'between', refKey: true, label: v.chart.description,
        extra: '<p class="howto">' + esc(v.how_to_read) + '</p>'}) + '</div>';
    }
    if (v.table) { h += rcFold('The passes, one by one', bpTableBlock(v.table), 'bp_table'); }
    if (v.how && v.how.length) { h += rcFold('How it is computed', '<ul class="small">' + v.how.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>', 'bp_how'); }
    return h + '</section>';
  }
  // T12: the passes, with "Show only" (after a wait / as you entered) and CSV where
  // RESULT_CONTROLS lists the table
  function bpTableBlock(t) {
    var key = 'between_passes', st = tst(key);
    var kinds = (t.kinds || []).map(function (k) { return k.id; });
    var on = activeOf(st, kinds);
    var idx = t.rows.map(function (r, i) { return i; }).filter(function (i) { return !on.length || on.indexOf(t.items[i].kind) >= 0; });
    var g = [];
    if (ctrlOn(key, 'filter_status') && kinds.length > 1) {
      g.push(tgroup('Show only', t.kinds.map(function (k) {
        var n = t.items.filter(function (it) { return it.kind === k.id; }).length;
        return tchip(key, 'filter', k.id, !!st.filter[k.id], esc(k.words) + ' <span class="n">' + n + '</span>');
      }).join('')));
    }
    if (ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return bpTableBlock(t); }, csv: function (el) { acCsvAs(t, idx, el, key); },
      say: function () { return idx.length + ' of ' + t.rows.length + ' passes shown.'; }};
    var words = (t.kinds || []).filter(function (k) { return on.indexOf(k.id) >= 0; }).map(function (k) { return k.words.toLowerCase(); });
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, [on.length ? 'Showing the passes that enter ' + words.join(' or ') : '']) +
      '<div class="actabw"><table class="actab bptab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      idx.map(function (i) {
        return '<tr data-pass-id="' + esc(t.items[i].pass_id || '') + '">' + t.rows[i].map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div></div>';
  }
  // ------------------------------------------------------------------ strip break indicators
  // issue 95 rank 5: rules of thumb per checked pass, after the limits and apart from them: a
  // mark of their own (one to four bars in plain ink, never a colour or shape of the limit
  // marks), no count, no filter, no sort, not in the copied rows or the CSV. Hidden while the
  // table shows one kind of limit row only.
  function breakOf(v) { return v.break_indicators && !limitsFiltered() ? v.break_indicators : null; }
  function levelMark(n) {
    var s = '<svg class="lvl" viewBox="0 0 16 12" width="20" height="15" aria-hidden="true">';
    for (var i = 0; i < 4; i++) { s += '<rect class="' + (i < n ? 'on' : 'off') + '" x="' + (i * 4 + 0.5) + '" y="' + (8.5 - i * 2.5) + '" width="3" height="' + (3 + i * 2.5) + '"/>'; }
    return s + '</svg>';
  }
  function breakTip(r) { return [r.sentence].concat(r.details).join(' '); }
  function breakCell(r) {
    return (r.level ? levelMark(r.level) + '<b>' + esc(r.text) + '</b>' : '<span class="' + (r.status === 'STATED_FACT' ? '' : 'soft') + '">' + esc(r.text) + '</span>');
  }
  function breakRowOf(p, id) { return p.rows.filter(function (r) { return r.id === id; })[0] || null; }
  function breakTableRows(v, cols) {
    var b = breakOf(v), n = cols.length + 1;
    if (!b) { return ''; }
    var h = '<tr class="gh bh"><th colspan="' + n + '" scope="colgroup" id="break-indicators">' + esc(b.title) + '</th></tr>';
    if (!b.available) { return h + '<tr><td colspan="' + n + '" class="small soft">' + esc(b.reason) + '</td></tr>'; }
    h += '<tr class="bnote"><td colspan="' + n + '" class="small soft">' + esc(b.statement) + '</td></tr>';
    return h + b.checks.map(function (c) {
      return '<tr class="brow" data-brow="' + esc(c.id) + '"><th scope="row" class="c0">' + esc(c.name) + '</th>' + cols.map(function (col) {
        var p = b.passes.filter(function (x) { return x.pass_id === col.pass_id; })[0], r = p && breakRowOf(p, c.id);
        if (!r) { return '<td></td>'; }
        var pin = ctrlOn('limits', 'pin_pass') && S.ix.pass === col.pass_id;
        return '<td class="' + (pin ? 'pinned' : '') + '"><span class="bcell mark" tabindex="0" data-tip="' + esc(p.short + ': ' + breakTip(r)) + '" aria-label="' + esc(p.short + ': ' + breakTip(r)) + '">' + breakCell(r) + '</span></td>';
      }).join('') + '</tr>';
    }).join('');
  }
  // under the rows: what the bars mean, the stock, where the rules come from
  function breakFootHtml(v) {
    var b = breakOf(v);
    if (!b || !b.available) { return ''; }
    var s = b.stock;
    return '<div class="bfoot small"><p class="bbands"><span>Share of the strip\'s flow stress:</span>' + b.bands.map(function (x) { return '<span>' + levelMark(x.level) + ' ' + esc(x.text) + '</span>'; }).join('') + '</p>' +
      '<p class="soft">' + esc(b.source_line) + '</p>' +
      (s.entered ? '<p class="bstock"><b>The stock</b></p><ul>' + s.rows.map(function (r) { return '<li data-stock="' + esc(r.id) + '">' + esc(r.sentence) + '</li>'; }).join('') +
        (s.missing.length ? '<li class="soft">Not assessed, not entered: ' + esc(s.missing.map(function (t) { return t.charAt(0).toLowerCase() + t.slice(1); }).join(', ')) + '.</li>' : '') + '</ul><p class="soft">' + esc(s.source_line) + '</p>'
        : '<p class="soft">' + esc(s.sentence) + '</p>') + '</div>';
  }
  function breakList(rows) {
    return '<ul class="blist">' + rows.map(function (r) {
      return '<li data-brow="' + esc(r.id) + '"><span class="bmk">' + (r.level ? levelMark(r.level) : '') + '</span><div><p>' + esc(r.short || r.sentence) + '</p>' +
        (r.details.length || r.short ? '<details class="rdet"><summary>details</summary>' + (r.short ? r.sentence_lines : []).concat(r.details).map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details>' : '') + '</div></li>';
    }).join('') + '</ul>';
  }
  function breakHead(b, anchor) { return '<h4 class="grp"' + (anchor ? ' id="break-indicators"' : '') + '>' + esc(b.title) + '</h4><p class="small soft">' + esc(b.available ? b.statement : b.reason) + '</p>'; }
  // the pass on show; the bars' meaning and the stock are under the whole-route table where the
  // card shows that table too
  function breakPassHtml(v, p) {
    var b = breakOf(v);
    if (!b) { return ''; }
    var mine = b.available ? b.passes.filter(function (x) { return x.pass_id === p.pass_id; })[0] : null;
    if (b.available && !mine) { return ''; }
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    return '<div class="breaks">' + breakHead(b, alone) + (mine ? breakList(mine.rows) + (alone ? breakFootHtml(v) : '') : '') + '</div>';
  }
  // a phone: one block per row, the passes beside each other
  function breakBlocks(v) {
    var b = breakOf(v);
    if (!b) { return ''; }
    if (!b.available) { return '<div class="breaks">' + breakHead(b, true) + '</div>'; }
    return '<div class="breaks">' + breakHead(b, true) + '<ul class="bblocks">' + b.checks.map(function (c) {
      return '<li data-brow="' + esc(c.id) + '"><p class="cbn">' + esc(c.name) + '</p><div class="bcells">' + b.passes.map(function (p) {
        var r = breakRowOf(p, c.id);
        return r ? '<span class="bcell mark" tabindex="0" data-tip="' + esc(p.short + ': ' + breakTip(r)) + '" aria-label="' + esc(p.short + ': ' + breakTip(r)) + '"><span class="soft">' + esc(p.short) + '</span> ' + breakCell(r) + '</span>' : '';
      }).join('') + '</div></li>';
    }).join('') + '</ul>' + breakFootHtml(v) + '</div>';
  }
  // ------------------------------------------------------------------ the 3D view (issue 97)
  // The toggle "3D view" in the top bar is off by default; its state is kept with
  // the unsent answers in this tab's session store (as the set-up view is). With it on, step 3
  // "Your mill" opens with a schematic mill drawn from the answers: each part is a place (the
  // table band_plain.MILL_PLACES, sent as meta.mill_places) that leads to its questions in the
  // form below; a band cause result gets the card "On the mill" after the headline, with the
  // place of the selected cause highlighted and the bands drawn on the strip; the card and the
  // shortlist share one frame (m3dPairOpen), in which the card stays in view while the shortlist
  // is read. What the model shows is data (m3dShow: a place, a name, bands, nozzles), so that
  // another result can drive it. With it off the
  // page is exactly as without it: no slot, no canvas, no request. three.js
  // (/vendor/three.min.js) is loaded only when the toggle is turned on. The model is a drawing,
  // never a computation: sizes come from the answers where given, typical proportions where not.
  var V3 = {on: false, gl: null, lib: null, r: null, canvas: null, scene: null, cam: null, root: null,
    parts: {}, anchors: {}, corners: null, info: {}, spin: [], ticks: null, path: null, key: null, mode: null,
    selAlso: [], from: null, going: false, also: [], seen: null, seenKey: '', tags: [], shut: false, over: null, fault: null, builds: 0, made: 0, az: 0, el: 0, dist: 10, home: null, target: null, view: null, move: null, sel: null, hover: null, hi: null, name: '',
    noz: [], nozHi: {}, status: null, by: 'limit', subs: {}, coils: {}, strips: [], pb: null, side: 'pass', playing: false, raf: 0, last: 0, t: 0, slot: null, visible: true,
    ov: null, ovKey: '', show: '', why: '', val: '', route: 0, halves: [], shakeRaf: 0, mats: [], entries: [], drag: null, ro: null, io: null, mq: null, legend: true, pin: '', failed: false};
  function m3dWords() { return (M && M.mill_places && M.mill_places.words) || {}; }
  function m3dPlace(id) {
    var mp = M.mill_places;
    if (id === mp.off.id) { return mp.off; }
    return mp.places.filter(function (p) { return p.id === id; })[0] || null;
  }
  function m3dReduce() { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  // WebGL is asked for once, only when the toggle is turned on
  function m3dGl() {
    if (V3.gl === null) {
      try {
        var c = document.createElement('canvas'), g = window.WebGLRenderingContext ? (c.getContext('webgl2') || c.getContext('webgl')) : null;
        V3.gl = !!g;
        var lose = g && g.getExtension('WEBGL_lose_context'); if (lose) { lose.loseContext(); }
      } catch (err) { V3.gl = false; }
    }
    return V3.gl;
  }
  function m3dLoad() {
    if (window.THREE) { return Promise.resolve(window.THREE); }
    if (!V3.lib) {
      V3.lib = new Promise(function (resolve, reject) {
        var s = document.createElement('script');
        s.src = '/vendor/three.min.js';
        s.onload = function () { if (window.THREE) { resolve(window.THREE); } else { reject(new Error('the 3D library did not load')); } };
        s.onerror = function () { V3.lib = null; reject(new Error('the 3D library did not load')); };
        document.head.appendChild(s);
      });
    }
    return V3.lib;
  }

  // ------------------------------------------------------------------ the toggle
  function m3dToggle(bar) {
    var saved = ssGet();
    var w = m3dWords();
    var lab = document.createElement('label');
    lab.className = 't3d noprint';
    lab.innerHTML = '<input type="checkbox" id="t3d" role="switch" data-t3d="1"> <span>' + esc(w.toggle || '3D view') + '</span>';
    var no = document.createElement('span');
    no.className = 't3d-no small soft noprint'; no.id = 't3d-no'; no.hidden = true;
    bar.insertBefore(lab, bar.querySelector('[data-new]'));
    bar.insertBefore(no, bar.querySelector('[data-new]'));
    V3.shut = !!saved && saved.view3d_shut === true;
    if (saved && saved.view3d === true) {
      if (m3dGl()) { V3.on = true; lab.querySelector('input').checked = true; } else { m3dNoGl(); }
    }
  }
  function m3dNoGl() {
    var i = document.getElementById('t3d'), no = document.getElementById('t3d-no');
    V3.on = false;
    if (i) { i.checked = false; i.disabled = true; }
    if (no) { no.textContent = m3dWords().unavailable || '3D is not available on this computer.'; no.hidden = false; }
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-t3d')) { return; }
    if (t.checked && !m3dGl()) { m3dNoGl(); announce(m3dWords().unavailable || ''); return; }
    V3.on = t.checked;
    if (!V3.on) { m3dOff(); }
    if (persistTimer) { clearTimeout(persistTimer); }
    persistNow();                           // kept at once: a reload right after keeps it
    m3dRedraw();
  });
  // the current view drawn again, with or without the 3D parts
  function m3dRedraw() {
    if (S.view === 'input') { render(); }
    else if (document.getElementById('elapsed')) { m3dwRedraw(); }
    else if (S.view === 'run' && S.run && S.summary && app.querySelector('.result') && m3dHas(S.summary)) { rerenderResult(); }
  }
  function m3dBandResult(sum) { return !!sum && sum.way_in !== 'setup' && !sum.fault_kind; }
  function m3dHas(sum) { return m3dBandResult(sum) || m3dfResult(sum) || m3dsResult(sum); }     // a result with the card "On the mill"
  function m3dInput(mode) { return mode === 'mill' || mode === 'see' || mode === 'rolling'; }     // a step: the model is drawn from the answers as they stand
  // off: the renderer and its drawing context are given back; nothing of the 3D view stays
  function m3dOff() {
    m3dStop();
    if (V3.r) { try { V3.r.dispose(); V3.r.forceContextLoss(); } catch (err) { /* already gone */ } }
    if (V3.canvas && V3.canvas.parentNode) { V3.canvas.parentNode.removeChild(V3.canvas); }
    if (V3.ro) { V3.ro.disconnect(); } if (V3.io) { V3.io.disconnect(); }
    V3.r = null; V3.canvas = null; V3.scene = null; V3.root = null; V3.key = null; V3.mode = null; V3.mats = [];
    V3.sel = null; V3.from = null; V3.selAlso = []; V3.entries = []; V3.hover = null; V3.slot = null; V3.target = null; V3.view = null; V3.move = null; V3.touched = false; V3.bands = null; V3.corners = null; V3.labAt = null;
    V3.status = null; V3.subs = {}; V3.coils = {}; V3.strips = []; V3.pb = null; V3.side = 'pass'; V3.playing = false;
    V3.ov = null; V3.ovKey = ''; V3.halves = []; V3.seen = null; V3.seenKey = ''; V3.tags = []; V3.also = []; V3.over = null; m3dvForget();
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
  }

  // ------------------------------------------------------------------ the slots in the views
  function m3dTools(result) {
    return '<div class="m3d-tools" role="group" aria-label="The view of the model">' +
      '<span class="m3d-tset">' + (result ? '<button type="button" class="btn" data-m3d-act="play" aria-pressed="false">Pause</button>' : '') +
      '<button type="button" class="btn" data-m3d-act="in" aria-label="Zoom in">+</button><button type="button" class="btn" data-m3d-act="out" aria-label="Zoom out">−</button></span>' +
      Object.keys(M3D_VIEWS).map(function (k) { return '<button type="button" class="btn" data-m3d-view-go="' + k + '" aria-pressed="false">' + M3D_VIEWS[k].label + '</button>'; }).join('') +
      '<button type="button" class="btn" data-m3d-act="reset">Reset view</button></div>';
  }
  function m3dStage(result) {
    return '<div class="m3d-stage"><div class="m3d-view"></div><div class="m3d-labels" aria-hidden="true"></div>' + (result === null ? '' : '<div class="m3d-key" hidden></div>') +
      '<p class="m3d-msg" role="status">Loading the 3D view…</p>' + m3dTools(result) + '</div>';
  }
  function m3dHonest(more) {
    var w = m3dWords();
    return '<p class="m3d-honest"><span aria-hidden="true">ⓘ</span> ' + esc(w.honest || '') + (more ? ' ' + esc(more) : '') + '</p>';
  }
  // the colours of the parts (a fold, open at first)
  function m3dLegend(bands) {
    var w = m3dWords();
    function item(token, label, id) { return '<li data-kind="' + id + '"><span class="m3d-sw" style="background:var(' + token + ')" aria-hidden="true"></span>' + esc(label) + '</li>'; }
    return '<details class="m3d-legend" data-m3d-legend="1"' + (V3.legend ? ' open' : '') + '><summary>' + esc(w.legend || '') + '</summary><ul>' +
      M.mill_places.kinds.map(function (k) { return item(k.token, k.label, k.id); }).join('') + item('--orange', w.legend_selected || '', 'selected') +
      (bands ? item('--m3-band', bands === true ? w.legend_band || '' : bands, bands === true ? 'band' : 'seen') : '') + '</ul></details>';
  }
  document.addEventListener('toggle', function (e) {
    if (e.target.getAttribute && e.target.getAttribute('data-m3d-legend')) { V3.legend = e.target.open; m3dPin(); if (V3.slot) { m3dStick(); } }
  }, true);
  // step 3: the model at the top of the step, its places below it; on a wide window beside the
  // questions (the frame .m3dcols, closed by m3dMillEnd after the last question)
  function m3dMillSlot() {
    if (!V3.on || !M.mill_places) { return ''; }
    return '<div class="m3dcols"><div class="m3d" data-m3d="mill" data-m3d-state="loading" role="group" aria-label="The mill in 3D: its parts lead to their questions">' +
      '<div class="m3d-grid">' + m3dStage(null) + '<div class="m3d-side" id="m3d-side">' + m3dSideMill() + '</div></div>' +
      '<div class="m3d-places" role="group" aria-label="Places on the mill">' + m3dPlaceButtons() + '</div>' + m3dHonest() + m3dLegend(false) + '</div><div class="m3dform">';
  }
  function m3dMillEnd() { return V3.on && M.mill_places ? '</div></div>' : ''; }
  function m3dPlaceButtons() {
    var mp = M.mill_places;
    return mp.places.concat([mp.off]).map(function (p) {
      var n = p.id === mp.off.id ? 0 : m3dTypical(p.id);
      return '<button type="button" class="m3d-pl' + (V3.sel === p.id ? ' on' : '') + '" data-m3d-place="' + esc(p.id) + '" aria-pressed="' + (V3.sel === p.id ? 'true' : 'false') + '">' +
        esc(p.label) + (n ? '<span class="m3d-mark" title="' + n + ' key value' + (n === 1 ? ' is' : 's are') + ' still typical"><span aria-hidden="true">!</span><span class="sr"> (' + n + ' key value' + (n === 1 ? '' : 's') + ' still typical)</span></span>' : '') + '</button>';
    }).join('');
  }
  // a key ("ask first") question of step 3 at this place, still at the typical value or unknown
  function m3dTypical(place) {
    var mp = M.mill_places, n = 0;
    M.questions.forEach(function (q) {
      if (q.step !== 'mill' || !q.ask_first || mp.questions[q.id] !== place || !document.getElementById('f-q-' + q.id)) { return; }
      var v = val(q.id);
      if (v === null || (Array.isArray(v) && !v.length) || (q.origin_tracked && (S.answers.origins[q.id] || 'preset') === 'preset')) { n += 1; }
    });
    return n;
  }
  function m3dFoldTitle(det) {
    var t = det.querySelector(':scope > summary .a-title') || det.querySelector(':scope > summary .g-title') || det.querySelector(':scope > summary');
    return t ? t.textContent.trim() : '';
  }
  // the question groups of a place in the form as drawn now: a fold of "More details" or an
  // add-on group (its title), or a key question outside any fold (its wording)
  function m3dEntries(place) {
    var mp = M.mill_places, out = [], seen = {};
    M.questions.forEach(function (q) {
      if (q.step !== 'mill' || mp.questions[q.id] !== place) { return; }
      var node = document.getElementById('f-q-' + q.id);
      if (!node || !app.contains(node)) { return; }
      var det = node.closest('details'), key = det ? 'd:' + (det.getAttribute('data-more') || det.getAttribute('data-group') || '') : 'q:' + q.id;
      if (!seen[key]) { seen[key] = {node: det || node, first: node, title: det ? m3dFoldTitle(det) : qWord(q), n: 0, key: q.ask_first && !det}; out.push(seen[key]); }
      seen[key].n += 1;
    });
    function group(gid, also) {
      var det = app.querySelector('details[data-group="' + gid + '"]') || app.querySelector('details[data-more="fold_' + gid + '"]');
      if (det) { out.push({node: det, first: det, title: m3dFoldTitle(det), n: 0, also: also}); }
    }
    Object.keys(mp.groups).forEach(function (gid) { if (mp.groups[gid] === place) { group(gid, false); } });
    (mp.also[place] || []).forEach(function (gid) { group(gid, true); });
    return out;
  }
  function m3dSideMill() {
    if (!V3.sel) {
      return '<h3>Your mill in 3D</h3><p class="small">Select a part on the model, or a place in the list, to see its questions. Drag to turn the model, + and − to zoom.</p>' +
        '<p class="small soft">A <span class="m3d-mark" aria-hidden="true">!</span> marks a place with key values still at the typical ones.</p>';
    }
    var p = m3dPlace(V3.sel), es = V3.entries, n = V3.sel === M.mill_places.off.id ? 0 : m3dTypical(V3.sel);
    var info = V3.info[V3.sel];
    return '<h3>' + esc(p.label) + '</h3>' + (p.help ? '<p class="small">' + esc(p.help) + '</p>' : '') +
      (info && info.size ? '<p class="small soft">Drawn: ' + esc(info.size) + '</p>' : '') +
      (n ? '<p class="small m3d-warn"><span class="m3d-mark" aria-hidden="true">!</span> ' + n + ' key value' + (n === 1 ? ' is' : 's are') + ' still the typical ' + (n === 1 ? 'one' : 'ones') + '.</p>' : '') +
      (es.length ? '<p class="small"><strong>Its questions</strong>' + (V3.from === 'form' ? ':' : ' (opened in the form):') + '</p><ul class="m3d-go">' + es.map(function (e, i) {
        return '<li><button type="button" class="btn link" data-m3d-go="' + i + '">' + esc(e.title) + '</button>' + (e.key ? ' <span class="small soft">key value</span>' : e.also ? ' <span class="small soft">also asked here</span>' : e.n > 1 ? ' <span class="small soft">' + e.n + ' values</span>' : '') + '</li>';
      }).join('') + '</ul>' : '<p class="small soft">No question of this place is shown on this way in.</p>');
  }
  // the result: the card "On the mill" after the headline (a band cause result only)
  function m3dCard(sum) {
    if (!V3.on || !M.mill_places || !m3dHas(sum) || m3dsResult(sum)) { return ''; }
    if (sum.fault_kind) { return m3dfCard(sum); }
    var bands = m3dBandsOf(sum).length > 0, rid = String(S.run && S.run.id);
    if (V3.mode !== 'result' || V3.runId !== rid) { V3.runId = rid; m3dvForget(); }      // another result: nothing drawn yet
    return '<section class="card noprint m3dcard" id="onmill"><h2>On the mill</h2>' +
      '<p class="howto">Orange is the part where the selected cause sits' + (bands ? ', dark stripes are the bands you saw' : '') + '. Select another cause in the shortlist to move it.</p>' + m3dvalHow() +
      '<div class="m3d" data-m3d="result" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the selected cause">' + m3dLegend(bands) +
      '<div class="m3d-grid"><div class="m3ds-bar" data-m3dv-part="bar">' + m3dvBar(sum) + '</div>' + m3dStage(true) + '<div class="m3d-side" id="m3d-side">' + m3dSideResult(sum) + '</div></div>' + m3dHonest(m3dWords().motion) + '</div></section>';
  }
  // the frame of the headline, the card and the shortlist: the card stays in view as long as the
  // shortlist is on the screen, and no longer (above it, or beside it on a wide window)
  function m3dPairOpen(sum) { return V3.on && M.mill_places && m3dHas(sum) ? '<div class="m3dpair"' + (V3.pin ? ' style="' + V3.pin + '"' : '') + '>' : ''; }
  function m3dPairClose(sum) { return m3dPairOpen(sum) ? '</div>' : ''; }
  // what is above the picture in the card scrolls away under the result bar; the shortlist then
  // starts below the part of the card that stays (both measured, as the words wrap)
  function m3dPin() {
    var card = app.querySelector('.m3dpair > .m3dcard'), pair = card && card.parentNode, bar = app.querySelector('.resbar');
    if (!card) { return; }
    var head = card.querySelector('.m3d-grid').getBoundingClientRect().top - card.getBoundingClientRect().top, top = bar ? bar.offsetHeight : 0;
    head = Math.max(0, Math.round(head) - 8);
    // kept for the next drawing of the page, which scrolls to an opened cause before this runs again
    V3.pin = '--m3bar:' + top + 'px;--m3head:' + head + 'px;--m3pin:' + (top + card.offsetHeight - head) + 'px';
    if (pair.getAttribute('style') !== V3.pin) { pair.setAttribute('style', V3.pin); }
  }
  function m3dCause(sum) {
    var id = S.openCause && sum.causes.some(function (c) { return c.id === S.openCause; }) ? S.openCause : sum.shortlist_ids[0];
    return sum.causes.filter(function (c) { return c.id === id; })[0] || null;
  }
  function m3dSideResult(sum) {
    if (sum.fault_kind) { return m3dfSide(sum); }
    var c = m3dCause(sum);
    if (!c) { return '<p class="small soft">No cause to show.</p>'; }
    var place = m3dPlace(M.mill_places.causes[c.id]), sv = sum.strip_view, h = m3dvPanel(sum);
    h += '<p class="small soft m3d-for">' + (c.id === sum.shortlist_ids[0] && c.id !== S.openCause ? 'Best-fitting cause' : 'Selected cause') + '</p>';
    h += '<h3>' + esc(c.name) + '</h3><p>' + standWords(c) + '</p>';
    h += '<p>Where on the mill: <strong>' + esc(place ? place.label : 'not placed') + '</strong>.</p>';
    var nz = m3dNozzlesOf(sum, c);
    if (nz.length) { h += '<p class="small">Nozzle' + (nz.length > 1 ? 's ' : ' ') + esc(nz.map(function (n) { return n.number; }).join(', ')) + ' drawn dark: weak or blocked' + (m3dPredictedNoz(sum).length ? ', or where the model puts the stripe' : '') + '.</p>'; }
    if (sv && sv.available && sv.observed_positions_m.length) {
      h += '<p class="small">Band' + (sv.observed_positions_m.length === 1 ? '' : 's') + ' you saw: ' +
        esc(sv.observed_positions_m.map(function (x) { return mmInt(x - sv.strip_start_m); }).join(', ')) + ' from the strip edge nearest nozzle 1. Drawn wider than to scale.</p>';
    }
    return h;
  }
  // the nozzles a nozzle cause points at: weak or blocked ones of the result, and the nozzle
  // nearest each position where the model puts a weak-nozzle stripe
  function m3dPredictedNoz(sum) {
    var sv = sum.strip_view, out = [];
    if (!sv || !sv.available || !sv.nozzles) { return out; }
    (sv.predicted || []).forEach(function (p) {
      if (p.kind !== 'blocked_or_low_level_nozzles') { return; }
      p.positions_m.forEach(function (x) {
        var best = null;
        sv.nozzles.forEach(function (n) { if (!best || Math.abs(n.position_m - x) < Math.abs(best.position_m - x)) { best = n; } });
        if (best) { out.push(best); }
      });
    });
    return out;
  }
  function m3dNozzlesOf(sum, c) {
    var sv = sum.strip_view;
    if (!c || M.mill_places.cause_nozzles.indexOf(c.id) < 0 || !sv || !sv.available || !sv.nozzles) { return []; }
    var by = {};
    sv.nozzles.forEach(function (n) { if (n.state && n.state !== 'healthy') { by[n.index] = n; } });
    m3dPredictedNoz(sum).forEach(function (n) { by[n.index] = n; });
    return Object.keys(by).map(function (k) { return by[k]; }).sort(function (a, b) { return a.index - b.index; });
  }
  function m3dBandsOf(sum) {
    var sv = sum.strip_view;
    return sv && sv.available ? sv.observed_positions_m.map(function (x) { return {x_m: x, width_m: isNum(sv.band_width_m) ? sv.band_width_m : null}; }) : [];
  }
  // what the model shows, as data: {place: the highlighted part, name: the words under its label,
  // nozzles: the nozzles drawn dark, bands: [{x_m on the barrel, width_m}], data: attributes of
  // the panel, also: more places lit with the first, seen: what is drawn on the exit strip besides
  // bands and tags: its small labels (06n_mill3d_steps.js), status: {place: kind of status} (a set-up result: 06l_mill3d_setup.js), subs: {place:
  // the words under its label}}. A cause result makes it here; step 3 shows only the selected place
  function m3dShowCause(sum) {
    if (sum.fault_kind) { return m3dfShow(sum); }
    var c = m3dCause(sum);
    return {place: c ? M.mill_places.causes[c.id] : null, name: c ? c.name : '', nozzles: m3dNozzlesOf(sum, c), bands: m3dBandsOf(sum), data: {'data-m3d-cause': c ? c.id : ''}};
  }
  function m3dShow(slot, show) {
    V3.hi = show.place || null; V3.name = show.name || ''; V3.also = show.also || []; V3.tags = show.tags || [];
    V3.status = show.status || null; V3.subs = show.subs || {};
    V3.nozHi = {};
    (show.nozzles || []).forEach(function (n) { V3.nozHi[n.index] = true; });
    m3dBands(show.bands || []); m3dqSeen(slot, show.seen || null);
    Object.keys(show.data || {}).forEach(function (k) { slot.setAttribute(k, show.data[k]); });
    m3dvApply(slot);
    slot.setAttribute('data-m3d-place', V3.hi || '');
    slot.setAttribute('data-m3d-bands', String(V3.bands ? V3.bandAt.length : 0));
    slot.setAttribute('data-m3d-nozzles', (show.nozzles || []).map(function (n) { return n.number; }).join(','));
  }

  // ------------------------------------------------------------------ sizes from the answers
  // In metres. Each size is the answer where one is given (marked given) and a typical
  // proportion where not; a size outside what a drawing can show is clamped and said so.
  function m3dDims(get, sv) {
    var info = {};
    function num(id) { var v = get(id); return isNum(v) && v > 0 ? v : null; }
    function first(id) { var v = get(id); return Array.isArray(v) && isNum(v[0]) && v[0] > 0 ? v[0] : null; }
    function mm(v) { return v === null ? null : v / 1000; }
    function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
    var L = sv && sv.available && isNum(sv.barrel_length_m) ? sv.barrel_length_m : mm(num('barrel_length'));
    var W = mm(num('strip_width')), gL = L !== null, gW = W !== null;
    if (L === null && W === null) { W = 1.2; L = 1.5; } else if (L === null) { L = W * 1.25; } else if (W === null) { W = L * 0.8; }
    L = clamp(L, 0.2, 6); W = clamp(W, 0.05, L);
    // the strip's place on the barrel: the middle unless the answers or the result say otherwise
    var zo = sv && sv.available && isNum(sv.strip_start_m) && isNum(sv.strip_end_m) ? (sv.strip_start_m + sv.strip_end_m - L) / 2 : num('strip_centre') !== null && gL ? mm(num('strip_centre')) - L / 2 : 0;
    zo = clamp(zo, -(L - W) / 2, (L - W) / 2);
    var rw = mm(num('wr_diameter')), gwr = rw !== null; rw = gwr ? clamp(rw / 2, 0.02, 1) : clamp(L * 0.09, 0.05, 0.4);
    var rb = mm(num('bur_diameter')) || mm(num('rs_backup_diameter')), gbr = rb !== null; rb = gbr ? clamp(rb / 2, rw, 2) : rw * 2.6;
    var rb2 = mm(num('bur_diameter_other')); rb2 = rb2 !== null ? clamp(rb2 / 2, rw, 2) : rb;
    var Lb = mm(num('rs_backup_barrel')); Lb = Lb !== null ? clamp(Lb, 0.2, 6) : L;
    // the spray header: nozzle count from the nozzle list, else barrel / spacing
    var lev = get('nozzle_levels'), pitch = mm(num('nozzle_pitch')), n = Array.isArray(lev) && lev.length ? lev.length : 0;
    var gp = pitch !== null;
    if (!n) { n = Math.round(L / (pitch || 0.05)); }
    n = clamp(n, 1, 400);
    if (!pitch) { pitch = L / n; }
    var noz = [];
    if (sv && sv.available && sv.nozzles && sv.nozzles.length) {
      sv.nozzles.slice(0, 400).forEach(function (x) { noz.push({z: x.position_m - L / 2, number: x.number, index: x.index, level: x.level}); });
    } else {
      for (var i = 0; i < n; i++) { noz.push({z: (i - (n - 1) / 2) * pitch, number: i + 1, index: i, level: Array.isArray(lev) && isNum(lev[i]) ? lev[i] : 1}); }
    }
    // coils: the entry (unwind) coil and the exit (rewind) coil, their cores
    var Ru = mm(num('entry_coil_diameter')) || mm(num('reel_coil_radius')), gRu = Ru !== null; Ru = gRu ? clamp(Ru / 2, 0.1, 1.6) : 0.6;
    var Rr = mm(num('exit_coil_diameter')), gRr = Rr !== null;
    if (Rr !== null) { Rr = Rr / 2; } else if (num('coil_outer') !== null) { Rr = mm(num('coil_outer')); gRr = true; }
    Rr = gRr ? clamp(Rr, 0.1, 1.6) : 0.45;
    var cu = mm(num('ac_entry_core')) || mm(num('reel_core_radius')); cu = cu !== null ? clamp(cu / 2, 0.03, Ru * 0.95) : (num('coil_inner') !== null ? clamp(mm(num('coil_inner')), 0.03, Ru * 0.95) : Math.min(0.25, Ru * 0.5));
    var cr = mm(num('ac_exit_core')); cr = cr !== null ? clamp(cr / 2, 0.03, Rr * 0.95) : (num('coil_inner') !== null ? clamp(mm(num('coil_inner')), 0.03, Rr * 0.95) : Math.min(0.25, Rr * 0.5));
    // rolls outside the stand
    var re = mm(num('entry_roller_radius')), gre = re !== null; re = gre ? clamp(re / 2, 0.03, 0.6) : 0.12;
    var rd = mm(first('deflector_diameters')) || mm(num('deflector_radius')) || mm(num('exit_roller_radius')), grd = rd !== null; rd = grd ? clamp(rd / 2, 0.03, 0.6) : 0.12;
    var ri = mm(num('ironing_roll_diameter')), gri = ri !== null; ri = gri ? clamp(ri / 2, 0.03, 0.5) : 0.1;
    // the rolls the strip turns between a reel and the gap (the list "Rolls the strip turns"):
    // in the order of the list, the first nearest the stand; at most six a side are drawn
    var idle = {entry: [], exit: []}, idleN = {entry: 0, exit: 0};
    (Array.isArray(get('idle_rolls')) ? get('idle_rolls') : []).forEach(function (r) {
      if (!r || !idle[r.side] || !isNum(r.diameter_m) || r.diameter_m <= 0) { return; }
      idleN[r.side] += 1;
      if (idle[r.side].length < 6) { idle[r.side].push({r: clamp(r.diameter_m / 2000, 0.03, 0.6), mm: r.diameter_m, name: r.name || ''}); }
    });
    function idleWords(s) {
      var n = idleN[s], k = idle[s].length;
      return n ? '; ' + n + ' more roll' + (n === 1 ? '' : 's') + ' the strip turns: ' + idle[s].map(function (o) { return (o.name ? o.name + ' ' : '') + mmw(o.r * 2); }).join(', ') + (n > k ? ' (' + k + ' drawn)' : '') : '';
    }
    // the free spans are drawn between 1.2 and 2.4 m so that the stand stays readable
    var Se = mm(num('entry_span')), Sx = mm(num('exit_span'));
    var gSe = Se !== null, gSx = Sx !== null;
    var Se2 = clamp(gSe ? Se : 2, 1.2, 2.4), Sx2 = clamp(gSx ? Sx : 2.2, 1.6, 2.6);
    var xG = num('gauge_distance'), xS = num('shapemeter_distance');
    var gxG = xG !== null, gxS = xS !== null;
    xG = clamp(gxG ? xG : Sx2 * 0.3, 0.45, Sx2 - 0.9);
    xS = clamp(gxS ? xS : Sx2 * 0.62, xG + 0.45, Sx2 - 0.4);
    var zc = num('shapemeter_zone_width'), zn = num('shapemeter_zone_count');
    var gpos = num('gauge_position');
    function said(v, given, unit) { return v + (given ? '' : ' (typical size)'); }
    function mmw(m) { return Math.round(m * 1000).toLocaleString('en-GB') + ' mm'; }
    function mw(m) { return sig(m, 2) + ' m'; }
    info.work_rolls = {size: said(mmw(rw * 2) + ' across, barrel ' + mmw(L), gwr && gL)};
    info.backup_rolls = {size: said(mmw(rb * 2) + ' across' + (rb2 !== rb ? ' (the other ' + mmw(rb2 * 2) + ')' : ''), gbr)};
    info.sprays = {size: noz.length + ' nozzle' + (noz.length === 1 ? '' : 's') + (gp || (Array.isArray(lev) && lev.length) ? ', ' + mmw(pitch) + ' apart' : ' (typical spacing)')};
    info.unwind = {size: said('coil ' + mmw(Ru * 2) + ' across', gRu)};
    info.rewind = {size: said('coil ' + mmw(Rr * 2) + ' across', gRr)};
    info.entry_rolls = {size: said('roll ' + mmw(re * 2) + ' across', gre) + '; free length ' + (gSe ? mw(Se) + (Se2 !== Se ? ', drawn as ' + mw(Se2) : '') : 'typical') + idleWords('entry')};
    info.exit_rolls = {size: said('roll ' + mmw(rd * 2) + ' across', grd) + '; free length ' + (gSx ? mw(Sx) + (Sx2 !== Sx ? ', drawn as ' + mw(Sx2) : '') : 'typical') + idleWords('exit')};
    info.ironing = {size: said('roll ' + mmw(ri * 2) + ' across', gri)};
    info.strip = {size: said(mmw(W) + ' wide', gW) + '; its thickness is not to scale'};
    info.gauge = {size: gxG ? mw(xG) + ' after the gap' : 'typical place'};
    info.shapemeter = {size: gxS ? mw(xS) + ' after the gap' : 'typical place'};
    info.stand = {size: 'schematic'}; info.gap = {size: 'schematic'}; info.drive = {size: 'schematic'}; info.oil = {size: 'schematic'};
    return {L: L, Lb: Lb, W: W, zo: zo, pitch: pitch, idle: idle, rw: rw, rb: rb, rb2: rb2, noz: noz, Ru: Ru, Rr: Rr, cu: cu, cr: cr, re: re, rd: rd, ri: ri,
      Se: Se2, Sx: Sx2, xG: xG, xS: xS, zc: zc ? zc / 1000 : null, zn: zn, gpos: gpos !== null ? gpos / 1000 : null, info: info};
  }

  // ------------------------------------------------------------------ colours
  // each kind of part has one colour (band_plain.MILL_PART_KINDS: its name in the legend and its
  // CSS token, light and dark) and one finish; orange is only ever the selected place
  function m3dTok(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888888'; }
  function m3dPal() {
    var pal = {bg: m3dTok('--m3-bg'), floor: m3dTok('--m3-floor'), edge: m3dTok('--m3-edge'), core: m3dTok('--m3-core'),
      tick: m3dTok('--m3-core'), hi: m3dTok('--orange'), band: m3dTok('--m3-band'), neutral: m3dTok(M.mill_places.neutral.token), status: {}};
    M.mill_places.row_kinds.forEach(function (k) { pal.status[k.id] = m3dTok(k.token); });
    M.mill_places.kinds.forEach(function (k) { pal[k.id] = m3dTok(k.token); });
    return pal;
  }
  // stripes across the screen on a material (its uniform "stripe"): a status that has the colour of
  // another one is told apart by them, on the part as in the legend
  function m3dStripes(sh) {
    sh.uniforms.m3Stripe = this.userData.stripe; sh.uniforms.m3To = this.userData.stripeTo;
    sh.fragmentShader = 'uniform float m3Stripe;\nuniform vec3 m3To;\n' + sh.fragmentShader.replace('#include <opaque_fragment>',
      'if (m3Stripe > 0.5 && mod(gl_FragCoord.x + gl_FragCoord.y, 14.0) < 6.0) { outgoingLight = mix(outgoingLight, m3To, 0.8); }\n#include <opaque_fragment>');
  }
  var M3D_FINISH = {strip: [0.28, 0.3], work: [0.3, 0.3], backup: [0.25, 0.42], guide: [0.25, 0.38], frame: [0, 0.8],
    spray: [0.1, 0.5], measure: [0.05, 0.55], drive: [0.05, 0.65]};       // metalness, roughness

  // ------------------------------------------------------------------ the line of the strip
  // The strip runs over the top of each roll it meets: straight between two rolls (their upper
  // common tangent), round the roll between its two tangent points. circles: {x, y, r}, in the
  // running direction; r = 0 is a point (the roll gap). Returns the points, the gap's index and on how
  // many of the rolls between the coils the strip lies
  function m3dPath(circles) {
    var pts = [], gap = 0, ang = [], lies = 0, at = [], i;
    for (i = 0; i < circles.length - 1; i++) {
      var a = circles[i], b = circles[i + 1], dx = b.x - a.x, dy = b.y - a.y, D = Math.hypot(dx, dy);
      ang.push(Math.atan2(dy, dx) + Math.acos(Math.max(-1, Math.min(1, (a.r - b.r) / D))));
    }
    function put(c, t) { pts.push([c.x + c.r * Math.cos(t), c.y + c.r * Math.sin(t)]); }
    circles.forEach(function (c, k) {
      at.push(pts.length);
      if (k === 0) { put(c, ang[0]); return; }
      if (k === circles.length - 1) { put(c, ang[k - 1]); return; }
      if (!c.r) { gap = pts.length; pts.push([c.x, c.y]); return; }
      var t0 = ang[k - 1], t1 = ang[k], n = Math.max(1, Math.ceil((t0 - t1) / 0.12));
      if (t1 >= t0) { put(c, (t0 + t1) / 2); return; }
      lies += 1;
      for (var j = 0; j <= n; j++) { put(c, t0 + (t1 - t0) * j / n); }
    });
    return {pts: pts, gap: gap, lies: lies, at: at};       // at: the first point on each circle
  }
  // a ribbon along points of that line: from z0 to z1 across the width, lifted off the strip
  function m3dRibbon(P, z0, z1, lift) {
    var T = window.THREE, n = P.length, g = new T.PlaneGeometry(1, 1, n - 1, 1), pos = g.attributes.position;
    for (var i = 0; i < n; i++) {
      var a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      var x = P[i][0] - (b[1] - a[1]) / l * lift, y = P[i][1] + (b[0] - a[0]) / l * lift;
      pos.setXYZ(i, x, y, z0); pos.setXYZ(n + i, x, y, z1);
    }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }

  // ------------------------------------------------------------------ the scene
  function m3dCreate() {
    var T = window.THREE;
    var r = new T.WebGLRenderer({antialias: true, alpha: false, preserveDrawingBuffer: true});
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    r.outputColorSpace = T.SRGBColorSpace;
    r.shadowMap.enabled = true; r.shadowMap.autoUpdate = false;     // drawn once per model: the parts only turn on the spot
    V3.r = r; V3.canvas = r.domElement; V3.made += 1;
    V3.canvas.className = 'm3d-canvas';
    V3.canvas.setAttribute('tabindex', '0');
    V3.canvas.setAttribute('role', 'img');
    V3.canvas.setAttribute('aria-label', 'The mill in 3D. Drag or use the arrow keys to turn it, + and − to zoom, 0 to reset.');
    V3.scene = new T.Scene();
    V3.cam = new T.PerspectiveCamera(30, 2, 0.1, 200);
    // one key light from above the operator side, a gentle light from all round
    V3.scene.add(new T.HemisphereLight(0xffffff, 0xa3adb2, 1.6));
    V3.key1 = new T.DirectionalLight(0xffffff, 2.3); V3.key1.castShadow = true;
    V3.key1.shadow.mapSize.set(2048, 2048); V3.key1.shadow.radius = 5; V3.key1.shadow.intensity = 0.45;
    V3.scene.add(V3.key1); V3.scene.add(V3.key1.target);
    V3.ray = new T.Raycaster();
    m3dEvents(V3.canvas);
    if (window.ResizeObserver) { V3.ro = new ResizeObserver(function () { m3dResize(); m3dDraw(); m3dPin(); m3dStick(); }); }
    if (window.IntersectionObserver) { V3.io = new IntersectionObserver(function (es) { V3.visible = es[es.length - 1].isIntersecting; if (V3.visible && V3.playing) { m3dLoop(); } }); }
    if (window.matchMedia && !V3.mq) {
      V3.mq = window.matchMedia('(prefers-color-scheme: dark)');
      var redo = function () { if (V3.r) { if (V3.slot && V3.root) { m3dvApply(V3.slot); } m3dColours(); m3dDraw(); } };
      if (V3.mq.addEventListener) { V3.mq.addEventListener('change', redo); } else if (V3.mq.addListener) { V3.mq.addListener(redo); }
    }
  }
  // what one model holds is given back: its geometries are shared, so each is freed once
  function m3dFree(root) {
    var seen = [];
    root.traverse(function (o) {
      [o.geometry, o.material].forEach(function (x) { if (x && seen.indexOf(x) < 0) { seen.push(x); x.dispose(); } });
      if (o.isInstancedMesh) { o.dispose(); }
    });
  }
  function m3dBuild(d) {
    var T = window.THREE, pal = m3dPal(), kinds = M.mill_places.place_kinds;
    if (V3.root) { V3.scene.remove(V3.root); m3dFree(V3.root); }
    var root = new T.Group(), cache = {}; V3.coils = {}; V3.seen = null; V3.seenKey = ''; V3.builds += 1;
    V3.root = root; V3.parts = {}; V3.anchors = {}; V3.mats = []; V3.spin = []; V3.info = d.info; V3.nozMeshes = []; V3.bands = null; V3.ov = null; V3.ovKey = ''; V3.halves = []; V3.stripCut = 0;
    // one box and one cylinder for the whole model, scaled; one material per kind and place
    var gBox = new T.BoxGeometry(1, 1, 1), gCyl = new T.CylinderGeometry(1, 1, 1, 56), gBoxE = new T.EdgesGeometry(gBox, 30), gCylE = new T.EdgesGeometry(gCyl, 30);
    var line = new T.LineBasicMaterial({color: pal.edge, transparent: true, opacity: 0.4});
    V3.line = line;
    function mat(role, place, opts) {
      opts = opts || {};
      var key = role + '|' + place + '|' + (opts.opacity || 1) + '|' + (opts.side || 0) + '|' + (opts.entry ? 1 : 0);
      if (cache[key]) { return cache[key]; }
      var f = M3D_FINISH[role] || [0, 0.8];
      var m = new T.MeshStandardMaterial({color: pal[role], roughness: f[1], metalness: f[0], transparent: !!opts.opacity,
        opacity: opts.opacity || 1, side: opts.side || 0, depthWrite: !opts.opacity});
      m.userData.stripe = {value: 0}; m.userData.stripeTo = {value: new T.Color(pal.bg)}; m.onBeforeCompile = m3dStripes;
      V3.mats.push({mat: m, role: role, place: place, keep: !!opts.keep, entry: !!opts.entry});
      cache[key] = m;
      return m;
    }
    function add(obj, place, parent) {
      (parent || root).add(obj);
      if (place) { obj.userData.place = place; (V3.parts[place] = V3.parts[place] || []).push(obj); }
      return obj;
    }
    function mesh(g, m) { var o = new T.Mesh(g, m); o.castShadow = !m.transparent; return o; }
    function outline(o, g) { var e = new T.LineSegments(g, line); e.userData.noPick = true; o.add(e); return o; }
    function cylZ(r, len, m, out) { var o = mesh(gCyl, m); o.rotation.x = Math.PI / 2; o.scale.set(r, len, r); return out ? outline(o, gCylE) : o; }
    function cylX(r, len, m) { var o = mesh(gCyl, m); o.rotation.z = Math.PI / 2; o.scale.set(r, len, r); return o; }
    function cylY(r, len, m, out) { var o = mesh(gCyl, m); o.scale.set(r, len, r); return out ? outline(o, gCylE) : o; }
    function box(w, h, dz, m) { var o = mesh(gBox, m); o.scale.set(w, h, dz); return outline(o, gBoxE); }
    function bar(w, h, dz, m) { var o = mesh(gBox, m); o.scale.set(w, h, dz); o.castShadow = false; return o; }
    function at(o, x, y, z) { o.position.set(x, y, z); return o; }
    // a roll: barrel, necks and a line along it that shows it turning (w: the way it turns)
    function roll(r, len, place, x, y, w, neck, z) {
      var g = new T.Group(), m = mat(kinds[place], place);
      g.add(cylZ(r, len, m, true));
      if (neck) { g.add(cylZ(r * 0.5, len + 2 * neck, m)); }
      g.add(at(bar(Math.max(r * 0.09, 0.006), Math.max(r * 0.04, 0.004), len * 0.999, mat('core', place)), 0, r * 0.99, 0));
      at(g, x, y, z || 0); add(g, place);
      V3.spin.push({obj: g, w: w / r});
      return g;
    }
    var L = d.L, W = d.W, zo = d.zo, rw = d.rw, rb = d.rb, rb2 = d.rb2, t = 0.006;
    // the stand: work and backup rolls between two housing windows
    var yWt = rw + t / 2, yWb = -rw - t / 2, yBt = yWt + rw + rb, yBb = yWb - rw - rb2;
    var zw = L / 2 + 0.3, nk = 0.3, zP = -(L / 2 + 1.25);
    // the upper and the lower half of the stack (what shakes when chatter is shown)
    function half(o, s) { V3.halves.push({obj: o, s: s}); return o; }
    half(roll(rw, L, 'work_rolls', 0, yWt, 1, nk), 1);
    half(roll(rw, L, 'work_rolls', 0, yWb, -1, nk), -1);
    half(roll(rb, d.Lb, 'backup_rolls', 0, yBt, -1, zw - d.Lb / 2), 1);
    half(roll(rb2, d.Lb, 'backup_rolls', 0, yBb, 1, zw - d.Lb / 2), -1);
    var hx = Math.max(rb, rb2) + 0.1, yTop = yBt + rb + 0.42, yBot = yBb - rb2 - 0.3, post = 0.18, dz = 0.3;
    // the housing window on the operator side (towards the viewer) is drawn see-through
    [-zw, zw].forEach(function (z) {
      var see = z > 0, hm = mat('frame', 'stand', see ? {opacity: 0.13} : null), cm = mat('frame', 'stand', see ? {opacity: 0.16} : null);
      [-1, 1].forEach(function (s) { add(at(box(post, yTop - yBot, dz, hm), s * (hx + post / 2), (yTop + yBot) / 2, z), 'stand'); });
      add(at(box(2 * hx + 2 * post, 0.24, dz, hm), 0, yTop + 0.12, z), 'stand');
      add(at(box(2 * hx + 2 * post, 0.24, dz, hm), 0, yBot - 0.12, z), 'stand');
      // chocks: the boxes that carry the roll necks
      half(add(at(box(1.35 * rb, 1.35 * rb, 0.22, cm), 0, yBt, z), 'stand'), 1);
      half(add(at(box(1.35 * rb2, 1.35 * rb2, 0.22, cm), 0, yBb, z), 'stand'), -1);
      half(add(at(box(1.7 * rw, 1.6 * rw, 0.2, cm), 0, yWt, z), 'stand'), 1);
      half(add(at(box(1.7 * rw, 1.6 * rw, 0.2, cm), 0, yWb, z), 'stand'), -1);
      // the gap cylinders between the top beam and the top backup chock
      var c0 = yBt + 0.675 * rb, c1 = yTop;
      add(at(cylY(Math.min(0.16, 0.45 * rb), c1 - c0, mat(kinds.gap, 'gap'), true), 0, (c0 + c1) / 2, z), 'gap');
    });
    // the roll gap itself: a thin line where the strip enters the bite
    add(at(bar(0.03, 0.014, W + 0.04, mat(kinds.gap, 'gap')), -Math.sqrt(rw * 0.004), 0, zo), 'gap');
    V3.anchors.stand = new T.Vector3(hx + post, yTop + 0.12, zw);
    V3.anchors.gap = new T.Vector3(0, (yBt + 0.675 * rb + yTop) / 2, zw);
    V3.anchors.work_rolls = new T.Vector3(0, yWt, zw + 0.1);
    V3.anchors.backup_rolls = new T.Vector3(0, yBt + rb * 0.7, d.Lb * 0.35);
    // the spray headers on the entry side, one per work roll, with their nozzles; the spray of a
    // nozzle is as wide as its share of the header, narrower for a weak one, none for a blocked one
    var hr = 0.045, hxp = -(rw + 0.24), nr = Math.min(0.022, d.pitch * 0.32);
    var nzm = new T.MeshStandardMaterial({color: 0xffffff, roughness: 0.5, metalness: 0.1});
    V3.mats.push({mat: nzm, role: 'spray', place: 'sprays', inst: true});
    V3.noz = d.noz;
    var gNoz = new T.CylinderGeometry(nr * 0.7, nr, 0.07, 10).rotateZ(Math.PI / 2);
    var x0 = hxp + 0.1, x1 = -rw * 0.93, gFan = new T.CylinderGeometry(1, 0.12, 1, 4, 1, true).rotateY(Math.PI / 4).rotateZ(-Math.PI / 2);
    [yWt + 0.03, yWb - 0.03].forEach(function (hy) {
      add(at(cylZ(hr, L + 0.16, mat('spray', 'sprays'), true), hxp, hy, 0), 'sprays');
      var im = new T.InstancedMesh(gNoz, nzm, d.noz.length), fan = new T.InstancedMesh(gFan, mat('spray', 'sprays', {opacity: 0.3, side: T.DoubleSide}), d.noz.length);
      var mx = new T.Matrix4(), q = new T.Quaternion();
      d.noz.forEach(function (n, i) {
        im.setColorAt(i, new T.Color(pal.spray));
        var lv = isNum(n.level) ? Math.max(0, Math.min(1, n.level)) : 1, on = lv > 0 ? 1 : 0;
        mx.compose(new T.Vector3((x0 + x1) / 2, hy, n.z), q, new T.Vector3(on * Math.abs(x1 - x0) + 1e-6, on * 0.02 + 1e-6, on * d.pitch * 0.7 * (0.35 + 0.65 * lv) + 1e-6));
        fan.setMatrixAt(i, mx);
      });
      fan.userData.noPick = true; im.castShadow = false; im.userData.at = [hxp + 0.06, hy];
      add(im, 'sprays'); add(fan, 'sprays'); V3.nozMeshes.push(im);
    });
    V3.anchors.sprays = new T.Vector3(hxp, yWt + 0.05, L / 2 + 0.06);
    // the rolls outside the stand and the coils; the rolls the strip turns stand between the
    // entry (or exit) roll and the coil, falling away gently so that the strip lies on each
    var rs = 0.155, lift = 0.035, idleG = 0.24;
    function side(list, x, r, R, s, fall) {
      var out = [], px = x, pr = r;
      list.forEach(function (o) { px += s * (pr + idleG + o.r); pr = o.r; out.push({x: px, r: o.r, name: o.name}); });
      var xc = px + s * (pr + (list.length ? 0.4 : 0.6) + R), S = Math.abs(xc - x);
      var drop = Math.max(0.26, 1.6 * fall * S);      // steeper than the strip arrives, then steeper still
      out.forEach(function (o) { var u = Math.abs(o.x - x) / S; o.y = -fall * S * u - (drop - fall * S) * u * u - o.r; });
      return {rolls: out, coil: {x: xc, y: -drop - R, r: R}};
    }
    var en = side(d.idle.entry, -d.Se, d.re, d.Ru, -1, 0), ex = side(d.idle.exit, d.Sx, d.rd, d.Rr, 1, 1.15 * lift / (d.Sx - d.xS));
    var xU = en.coil.x, yU = en.coil.y, xR = ex.coil.x, yR = ex.coil.y;
    var run = [en.coil].concat(en.rolls.slice().reverse(), [{x: -d.Se, y: -d.re, r: d.re}, {x: 0, y: 0, r: 0},
      {x: d.xS, y: lift - rs, r: rs}, {x: d.Sx, y: -d.rd, r: d.rd}], ex.rolls, [ex.coil]);
    var path = m3dPath(run), P = path.pts;
    V3.path = P; V3.pathGap = path.gap; V3.pathExit = path.at[en.rolls.length + 4]; V3.run = {xR: xR, yR: yR, lies: path.lies + ' of ' + run.filter(function (c, k) { return c.r && k > 0 && k < run.length - 1; }).length};
    var yF = Math.min(yBot - 0.24, yU - d.Ru - 0.15, yR - d.Rr - 0.15);
    // two pieces, before and after the gap: a set-up result colours the exit one
    V3.circles = run; V3.stripT = t / 2;
    V3.strips = [mat('strip', 'strip', {side: T.DoubleSide, entry: true}), mat('strip', 'strip', {side: T.DoubleSide})].map(function (m, k) {
      return add(mesh(m3dRibbon(k ? P.slice(path.gap) : P.slice(0, path.gap + 1), zo - W / 2, zo + W / 2, t / 2), m), 'strip');
    });
    V3.anchors.strip = new T.Vector3(d.xG + 0.2, 0.02, zo + W * 0.42);
    // coils on their reels (the core, the mandrel and a pedestal on the drive side)
    function coil(R, c, x, y, place) {
      var g = new T.Group(), m = mat('strip', place);
      var body = cylZ(R, W, m, true), rings = [], line1 = null;
      g.add(body);
      g.add(cylZ(c, W + 0.05, mat('core', place), true));
      // the wraps: thin rings on the end faces
      for (var k = 1; k < 5; k++) { var ring = new T.LineSegments(gCylE, line); ring.rotation.x = Math.PI / 2; ring.scale.set(c + (R - c) * k / 5, W + 0.004, c + (R - c) * k / 5); ring.userData.noPick = true; g.add(ring); rings.push(ring); }
      line1 = at(bar(R - c, Math.max(0.014, R * 0.03), W + 0.008, mat('core', place)), (R + c) / 2, 0, 0);
      g.add(line1);
      at(g, x, y, zo); add(g, place);
      var turn = {obj: g, w: -1 / R}; V3.spin.push(turn);
      V3.coils[place] = {R: R, c: c, x: x, y: y, body: body, rings: rings, line: line1, turn: turn, W: W};
      var fm = mat('frame', place);
      add(at(cylZ(c * 0.6, 0.5, fm), x, y, zo - (W / 2 + 0.25)), place);
      add(at(box(0.4, y + c - yF, 0.36, fm), x, (y + c + yF) / 2, zo - (W / 2 + 0.55)), place);
      return g;
    }
    coil(d.Ru, d.cu, xU, yU, 'unwind');
    coil(d.Rr, d.cr, xR, yR, 'rewind');
    V3.anchors.unwind = new T.Vector3(xU - d.Ru * 0.5, yU + d.Ru * 0.5, zo + W / 2);
    V3.anchors.rewind = new T.Vector3(xR + d.Rr * 0.5, yR + d.Rr * 0.5, zo + W / 2);
    // the ironing roll pressed on the rewind coil
    var ia = 1.0, ixr = xR + (d.Rr + d.ri) * Math.sin(ia), iyr = yR + (d.Rr + d.ri) * Math.cos(ia);
    V3.iron = roll(d.ri, W + 0.1, 'ironing', ixr, iyr, 1, 0.08, zo);
    V3.anchors.ironing = new T.Vector3(ixr, iyr, zo + W / 2 + 0.1);
    // entry and exit rolls, the rolls the strip turns, the flatness roll, the thickness gauge
    roll(d.re, W + 0.3, 'entry_rolls', -d.Se, -d.re, -1, 0.1, zo);
    roll(d.rd, W + 0.3, 'exit_rolls', d.Sx, -d.rd, -1, 0.1, zo);
    en.rolls.forEach(function (o) { roll(o.r, W + 0.3, 'entry_rolls', o.x, o.y, -1, 0.1, zo).userData.idle = true; });
    ex.rolls.forEach(function (o) { roll(o.r, W + 0.3, 'exit_rolls', o.x, o.y, -1, 0.1, zo).userData.idle = true; });
    V3.anchors.entry_rolls = new T.Vector3(-d.Se, -d.re, zo + W / 2 + 0.24);
    V3.anchors.exit_rolls = new T.Vector3(d.Sx, -d.rd, zo + W / 2 + 0.24);
    var fr = roll(rs, W + 0.25, 'shapemeter', d.xS, lift - rs, -1, 0.1, zo);
    if (d.zc && d.zc > 0.004) {
      var nzz = Math.min(80, Math.floor((W + 0.2) / d.zc));
      for (var k = 1; k < nzz; k++) { var rg = new T.LineSegments(gCylE, line); rg.rotation.x = Math.PI / 2; rg.scale.set(rs + 0.002, 0.004, rs + 0.002); rg.userData.noPick = true; rg.position.z = -((nzz * d.zc) / 2) + k * d.zc; fr.add(rg); }
    }
    V3.anchors.shapemeter = new T.Vector3(d.xS, lift - rs, zo + W / 2 + 0.2);
    var gm = mat(kinds.gauge, 'gauge'), gz0 = zo - (W / 2 + 0.3), gzh = zo + (d.gpos !== null ? Math.min(W / 2, Math.max(-W / 2, d.gpos - W / 2)) : 0);
    add(at(box(0.16, 0.36 - yF, 0.16, gm), d.xG, (0.36 + yF) / 2, gz0), 'gauge');
    [1, -1].forEach(function (s) {
      add(at(box(0.12, 0.09, gzh - gz0 + 0.1, gm), d.xG, s * 0.3, (gz0 + gzh) / 2 + 0.05), 'gauge');
      add(at(box(0.18, 0.15, 0.18, gm), d.xG, s * 0.2, gzh), 'gauge');
    });
    V3.anchors.gauge = new T.Vector3(d.xG, 0.33, gzh);
    // the main drive on the drive side: spindles, the pinion box, the motor
    var z1 = -(zw + 0.15), dm = mat(kinds.drive, 'drive');
    [yWt, yWb].forEach(function (y, j) {
      var len = Math.abs(zP + 0.35 - z1), sr = Math.max(0.035, rw * 0.35), g = new T.Group();
      g.add(cylZ(sr, len, dm)); g.add(at(bar(0.012, 0.01, len, mat('core', 'drive')), 0, sr, 0));
      at(g, 0, y, (z1 + zP + 0.35) / 2); add(g, 'drive'); V3.spin.push({obj: g, w: (j ? -1 : 1) / rw});
    });
    add(at(box(0.8, Math.max(0.8, 2 * rw + 0.5), 0.6, dm), 0, 0, zP), 'drive');
    add(cylZ(0.07, 0.5, dm), 'drive').position.set(0, 0, zP - 0.5);
    add(at(cylZ(0.38, 0.8, dm, true), 0, 0, zP - 1.05), 'drive');
    [zP, zP - 1.05].forEach(function (z) { add(at(box(0.6, Math.max(0.05, -0.36 - yF), 0.6, dm), 0, (yF - 0.36) / 2, z), 'drive'); });
    V3.anchors.drive = new T.Vector3(0, 0.38, zP - 1.05);
    // the rolling oil: a tank under the entry side, a pipe up to the headers
    var om = mat(kinds.oil, 'oil'), tx = -Math.max(d.Se * 0.5, 0.95), tz = -(L / 2 + 0.85), y1 = yWt + 0.03;
    add(at(cylZ(0.3, 0.9, om, true), tx, yF + 0.42, tz), 'oil');
    add(at(cylX(0.035, hxp - tx, om), (hxp + tx) / 2, yF + 0.42, tz), 'oil');
    add(at(cylY(0.035, y1 - (yF + 0.42), om), hxp, (y1 + yF + 0.42) / 2, tz), 'oil');
    add(at(cylZ(0.035, Math.abs(tz) - L / 2 - 0.08, om), hxp, y1, (tz - L / 2 - 0.08) / 2), 'oil');
    V3.anchors.oil = new T.Vector3(tx, yF + 0.72, tz + 0.2);
    // the floor (not a place), with the shadow of the line on it
    var fx0 = xU - d.Ru - 0.5, fx1 = ixr + d.ri + 0.5, fz0 = zP - 1.8, fz1 = Math.max(zw, zo + W / 2) + 0.7;
    var fl = new T.Mesh(gBox, new T.MeshStandardMaterial({color: pal.floor, roughness: 1}));
    fl.scale.set(fx1 - fx0, 0.004, fz1 - fz0);
    fl.position.set((fx0 + fx1) / 2, yF - 0.02, (fz0 + fz1) / 2); fl.receiveShadow = true;
    fl.userData.noPick = true; fl.userData.floor = true;
    V3.mats.push({mat: fl.material, role: 'floor', place: null, keep: true});
    root.add(fl);
    // the light and its shadow cover the floor
    var kl = V3.key1, hs = Math.hypot(fx1 - fx0, fz1 - fz0) / 2 + 0.5, sc = kl.shadow.camera;
    kl.target.position.set((fx0 + fx1) / 2, yF, (fz0 + fz1) / 2);
    kl.position.set((fx0 + fx1) / 2 - 3, yF + 11, (fz0 + fz1) / 2 + 5);
    sc.left = -hs; sc.right = hs; sc.top = hs; sc.bottom = -hs; sc.near = 1; sc.far = 30; sc.updateProjectionMatrix();
    // the strip moving: small dashes near both edges, carried along the path
    var len = m3dLengths(P), nt = Math.floor(len.total / 0.4), tk = new T.InstancedMesh(gBox, mat('tick', null, {keep: true}), nt * 2);
    tk.userData.noPick = true; tk.userData.floor = true; root.add(tk);
    V3.ticks = {mesh: tk, n: nt, total: len.total, seg: len.seg, z: W / 2 - 0.025, zo: zo};
    V3.scene.add(root);
    // the corners of every part: what a view must hold, and what a label must keep clear of
    V3.corners = {}; V3.home = {pts: [], dist: 10};
    root.updateMatrixWorld(true);
    Object.keys(V3.parts).forEach(function (pl) {
      V3.corners[pl] = V3.parts[pl].map(function (o) { return m3dCorners(new T.Box3().setFromObject(o)); });
    });
    V3.corners.strip = P.slice(1).map(function (b, i) {
      return [P[i], b].reduce(function (a, p) { return a.concat([new T.Vector3(p[0], p[1], zo - W / 2), new T.Vector3(p[0], p[1], zo + W / 2)]); }, []);
    });
    Object.keys(V3.corners).forEach(function (pl) { V3.corners[pl].forEach(function (c) { V3.home.pts = V3.home.pts.concat(c); }); });
    m3dTicks(0);
    V3.r.shadowMap.needsUpdate = true;
  }
  function m3dLengths(P) {
    var total = 0, seg = [];
    for (var i = 0; i < P.length - 1; i++) { var l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); seg.push(l); total += l; }
    return {total: total, seg: seg};
  }
  // the coils at other radii (metres; "Along the coil" played on a set-up result): the reels stay,
  // the wraps, the strip line and the roll pressed on the rewind coil follow
  function m3dCoils(Ru, Rr) {
    var d = V3.dims, moved = false, w = V3.coils;
    [['unwind', Ru], ['rewind', Rr]].forEach(function (x) {
      var o = w[x[0]], R = Math.max(x[1], o.c + 0.0005);
      if (Math.abs(o.R - R) < 1e-5) { return; }
      moved = true; o.R = R; o.turn.w = -1 / R;
      o.body.scale.set(R, o.W, R);
      o.rings.forEach(function (g, k) { var r = o.c + (R - o.c) * (k + 1) / 5; g.scale.set(r, o.W + 0.004, r); });
      o.line.scale.x = R - o.c; o.line.position.x = (R + o.c) / 2;
      V3.anchors[x[0]].set(o.x + (x[0] === 'unwind' ? -1 : 1) * R * 0.5, o.y + R * 0.5, d.zo + d.W / 2);
    });
    if (!moved) { return; }
    V3.circles[0].r = w.unwind.R; V3.circles[V3.circles.length - 1].r = w.rewind.R;
    var ia = 1.0, x = w.rewind.x + (w.rewind.R + d.ri) * Math.sin(ia), y = w.rewind.y + (w.rewind.R + d.ri) * Math.cos(ia);
    V3.iron.position.x = x; V3.iron.position.y = y; V3.anchors.ironing.x = x; V3.anchors.ironing.y = y;
    var path = m3dPath(V3.circles), P = path.pts, len = m3dLengths(P);
    V3.path = P; V3.pathGap = path.gap; V3.pathExit = path.at[V3.circles.length - 2 - d.idle.exit.length];
    V3.strips.forEach(function (s, k) { s.geometry.dispose(); s.geometry = m3dRibbon(k ? P.slice(path.gap + V3.stripCut) : P.slice(0, path.gap + 1), d.zo - d.W / 2, d.zo + d.W / 2, V3.stripT); });
    V3.ticks.total = len.total; V3.ticks.seg = len.seg; m3dTicks(0);
    // the shadow is drawn again only after a change that can be seen
    if (Math.abs((V3.shadeAt || 0) - w.unwind.R) > 0.02) { V3.shadeAt = w.unwind.R; V3.r.shadowMap.needsUpdate = true; }
  }
  // the bands on the strip after the gap and as rings on the rewind coil, at their places across
  // the width (metres on the barrel, as the result gives them)
  function m3dBands(bands) {
    var T = window.THREE, d = V3.dims, key = JSON.stringify(bands);
    if (V3.bands && V3.bandKey === key) { return; }
    if (V3.bands) { V3.root.remove(V3.bands); m3dFree(V3.bands); V3.mats = V3.mats.filter(function (x) { return x.role !== 'band' || x.seen; }); }
    V3.bands = null; V3.bandKey = key; V3.bandAt = [];
    if (!bands.length) { return; }
    var g = new T.Group(), m = new T.MeshStandardMaterial({color: m3dPal().band, roughness: 0.75, side: T.DoubleSide});
    V3.mats.push({mat: m, role: 'band', place: null, keep: true});
    // wide enough to be seen from the first view, never wider than the room between two bands
    var xs = bands.map(function (b) { return b.x_m; }).sort(function (a, b) { return a - b; }), near = 9;
    for (var i = 1; i < xs.length; i++) { if (xs[i] - xs[i - 1] > 1e-6) { near = Math.min(near, xs[i] - xs[i - 1]); } }
    var P = V3.path.slice(V3.pathGap), R = V3.run, ringG = new T.CylinderGeometry(1, 1, 1, 56, 1, true);
    bands.forEach(function (b) {
      var bw = Math.min(Math.max(b.width_m || 0, 0.075 * d.W), near * 0.6), z = b.x_m - d.L / 2;
      var s = new T.Mesh(m3dRibbon(P, z - bw / 2, z + bw / 2, 0.008), m); s.userData.place = 'strip'; s.userData.flat = true; g.add(s);
      var ring = new T.Mesh(ringG, m); ring.rotation.x = Math.PI / 2; ring.scale.set(d.Rr + 0.006, bw, d.Rr + 0.006);
      ring.position.set(R.xR, R.yR, z); ring.userData.place = 'strip'; g.add(ring);
      V3.bandAt.push({z: z, w: bw, mm: Math.round((z - (d.zo - d.W / 2)) * 1000)});
    });
    V3.bands = g; V3.root.add(g);
  }
  // the dashes moved on by adv metres of the drawing
  function m3dTicks(adv) {
    var tk = V3.ticks; if (!tk) { return; }
    var T = window.THREE, mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), size = new T.Vector3(0.05, 0.003, 0.014), p = new T.Vector3(), P = V3.path;
    V3.t = (V3.t + adv) % tk.total;
    m3dvMove(adv);
    for (var i = 0; i < tk.n; i++) {
      var s = (i * tk.total / tk.n + V3.t) % tk.total, j = 0;
      while (j < tk.seg.length - 1 && s > tk.seg[j]) { s -= tk.seg[j]; j += 1; }
      var a = P[j], b = P[j + 1], f = Math.min(1, s / tk.seg[j]), ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      e.set(0, 0, ang); q.setFromEuler(e);
      [tk.z, -tk.z].forEach(function (z, k) {
        p.set(a[0] + (b[0] - a[0]) * f - Math.sin(ang) * 0.007, a[1] + (b[1] - a[1]) * f + Math.cos(ang) * 0.007, tk.zo + z);
        mx.compose(p, q, size); tk.mesh.setMatrixAt(i * 2 + k, mx);
      });
    }
    tk.mesh.instanceMatrix.needsUpdate = true;
  }
  // the colours of every part: the selected place in orange, the others a little faded towards
  // the background while something is selected (not where the colour is a status), the part under the pointer a little brighter
  function m3dColours() {
    if (!V3.root) { return; }
    // a set-up result "by limit": the main piece of a part has the colour of its status, all the
    // rest is neutral; else each kind of part has its own colour
    var lim = V3.status && V3.by === 'limit' && !(V3.ov && V3.ov.pale);
    function said(x) { return !x.keep && !x.entry && x.place && x.role === M.mill_places.place_kinds[x.place] ? pal.status[V3.status[x.place]] : null; }
    function own(x) { return !lim || x.keep || x.role === 'core' ? pal[x.role] : said(x) || pal.neutral; }
    var T = window.THREE, pal = m3dPal(), mx = new T.Matrix4(), bg = new T.Color(pal.bg), hi = V3.hi, hov = V3.hover, striped = [], pale = V3.ov && V3.ov.pale;
    V3.r.setClearColor(bg, 1);
    V3.mats.forEach(function (x) {
      var c = new T.Color(own(x)), on = x.place && (x.place === hi || (hi && V3.also.indexOf(x.place) >= 0));
      if (x.inst) { c.set(0xffffff); }
      else if (on) { c.lerp(new T.Color(pal.hi), x.role === 'core' ? 0.5 : 0.9); }
      else if (hi && !x.keep && !lim) { c.lerp(bg, x.role === 'strip' ? 0.05 : 0.14); }
      // under the arrows of the computed values the parts are pale
      if (pale && !on && !x.inst && x.role !== 'floor') { c.lerp(bg, x.role === 'strip' ? 0.1 : 0.5); }
      x.mat.color.copy(c);
      if (x.mat.userData.stripe) {            // "depends on the estimate": striped, as in the legend
        x.mat.userData.stripe.value = lim && !on && !x.inst && !x.keep && x.role !== 'core' && said(x) && V3.status[x.place] === 'depends' ? 1 : 0;
        x.mat.userData.stripeTo.value.set(m3dTok('--card'));
        if (x.mat.userData.stripe.value && striped.indexOf(x.place) < 0) { striped.push(x.place); }
      }
      if (x.place && x.place === hov && !on) { x.mat.emissive.copy(x.inst ? new T.Color(own(x)) : c); x.mat.emissiveIntensity = 0.35; }
      else if (on && !x.inst) { x.mat.emissive.set(pal.hi); x.mat.emissiveIntensity = 0.18; }
      // a status keeps its colour in the shade: it must be read at a glance
      else if (lim && !x.inst && said(x)) { x.mat.emissive.copy(c); x.mat.emissiveIntensity = 0.6 * (1 - Math.max(c.r, c.g, c.b)); }
      else { x.mat.emissive.set(0x000000); }
    });
    if (lim && V3.slot) { V3.slot.setAttribute('data-m3ds-striped', striped.sort().join(' ')); }
    (V3.nozMeshes || []).forEach(function (im) {
      V3.noz.forEach(function (n, i) {
        var c = new T.Color(V3.nozHi[n.index] ? pal.band : hi === 'sprays' ? pal.hi : own({role: 'spray', place: 'sprays'}));
        if (hi && hi !== 'sprays' && !V3.nozHi[n.index] && !lim) { c.lerp(bg, 0.14); }
        im.setColorAt(i, c);
        // a marked nozzle is drawn larger, so that it is seen from the first view
        var k = V3.nozHi[n.index] ? 2.2 : 1;
        im.setMatrixAt(i, mx.makeScale(k, k, k).setPosition(im.userData.at[0], im.userData.at[1], n.z));
      });
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) { im.instanceColor.needsUpdate = true; }
    });
    V3.line.color.set(pal.edge); V3.line.opacity = hi ? 0.28 : 0.4;
  }

  // ------------------------------------------------------------------ the camera
  // three fixed views; each is a direction and the parts it must hold, fitted to the room the
  // canvas has above its buttons
  var M3D_VIEWS = {whole: {label: 'Whole line', az: -0.42, el: 0.46}, stand: {label: 'The stand', az: -0.62, el: 0.24,
    parts: ['work_rolls', 'backup_rolls', 'stand', 'gap', 'sprays']}, above: {label: 'From above', az: 0, el: 1.5}};
  function m3dCamera() {
    var c = V3.cam, tg = V3.target, ce = Math.cos(V3.el);
    c.position.set(tg.x + V3.dist * Math.sin(V3.az) * ce, tg.y + V3.dist * Math.sin(V3.el), tg.z + V3.dist * Math.cos(V3.az) * ce);
    c.lookAt(tg);
    c.updateMatrixWorld();
  }
  function m3dCorners(box) {
    var T = window.THREE, cs = [];
    [box.min.x, box.max.x].forEach(function (x) { [box.min.y, box.max.y].forEach(function (y) { [box.min.z, box.max.z].forEach(function (z) { cs.push(new T.Vector3(x, y, z)); }); }); });
    return cs;
  }
  // the nearest camera looking from (az, el) that keeps every point inside the free room
  // (margins in pixels: left, right, top, bottom): {target, dist}
  function m3dFit(pts, az, el, mg) {
    var T = window.THREE, w = V3.sizeW, h = V3.sizeH, ty = Math.tan(V3.cam.fov * Math.PI / 360), tx = ty * w / h;
    var ce = Math.cos(el), se = Math.sin(el), sa = Math.sin(az), ca = Math.cos(az);
    var out = new T.Vector3(sa * ce, se, ca * ce), right = new T.Vector3(ca, 0, -sa), up = new T.Vector3(-se * sa, ce, -se * ca);
    var q = pts.map(function (p) { return [p.dot(right), p.dot(up), p.dot(out)]; });
    var x0 = (2 * mg[0] / w - 1) * tx, x1 = (1 - 2 * mg[1] / w) * tx, y0 = (2 * mg[3] / h - 1) * ty, y1 = (1 - 2 * mg[2] / h) * ty;
    var td = (Math.min.apply(null, q.map(function (p) { return p[2]; })) + Math.max.apply(null, q.map(function (p) { return p[2]; }))) / 2;
    function room(D) {
      var a0 = -1e9, a1 = 1e9, b0 = -1e9, b1 = 1e9, ok = true;
      q.forEach(function (p) {
        var z = D - (p[2] - td); if (z < 0.2) { ok = false; return; }
        a0 = Math.max(a0, p[0] - x1 * z); a1 = Math.min(a1, p[0] - x0 * z); b0 = Math.max(b0, p[1] - y1 * z); b1 = Math.min(b1, p[1] - y0 * z);
      });
      return {ok: ok && a0 <= a1 && b0 <= b1, a: (a0 + a1) / 2, b: (b0 + b1) / 2};
    }
    var lo = 0.3, hi = 200;
    for (var i = 0; i < 36; i++) { var m = (lo + hi) / 2; if (room(m).ok) { hi = m; } else { lo = m; } }
    var r = room(hi);
    return {dist: hi, target: new T.Vector3().addScaledVector(right, r.a).addScaledVector(up, r.b).addScaledVector(out, td)};
  }
  // a fixed view: at once, or with a short move (never under reduced motion)
  function m3dView(id, move) {
    // the buttons stand in a column at the right of a low, wide picture, else in a row under the parts
    var v = M3D_VIEWS[id] || M3DV_VIEWS[id], pts = V3.home.pts, tb = V3.slot && V3.slot.querySelector('.m3d-tools'), col = tb && tb.offsetWidth < 160;
    if (v.parts) { pts = []; v.parts.forEach(function (pl) { V3.corners[pl].forEach(function (c) { pts = pts.concat(c); }); }); }
    if (v.hold && V3.ov && V3.ov.hold) { pts = pts.concat(V3.ov.hold); }
    var lab = V3.bandAt && V3.bandAt.length && V3.bands ? 1 : 0;       // room for the band labels, and above an overlay
    // clear of the key of an overlay: beside it in a low, wide picture, else below it
    var kb = V3.ov && V3.slot && V3.slot.querySelector('.m3d-key'), low = V3.sizeW > 2.2 * V3.sizeH;
    var f = m3dFit(pts, v.az, v.el, [kb && low ? kb.offsetLeft + kb.offsetWidth + 8 : 14, 14 + (col ? tb.offsetWidth : 0) + (id === 'above' && lab ? 72 : 0), kb && !low ? kb.offsetTop + kb.offsetHeight + 8 : 12, tb && !col ? tb.offsetHeight + 14 : 10]);
    if (id === 'whole') { V3.home.dist = f.dist; }
    V3.touched = false; V3.view = id;
    if (V3.slot) { V3.slot.setAttribute('data-m3d-view', id); }
    m3dViewButtons();
    m3dMove(move && !m3dReduce() && !document.hidden && V3.target ? {az: v.az, el: v.el, dist: f.dist, target: f.target} : null);
    if (!V3.move) { V3.az = v.az; V3.el = v.el; V3.dist = f.dist; V3.target = f.target; }
  }
  function m3dMove(to) {
    V3.move = to ? {to: to, from: {az: V3.az, el: V3.el, dist: V3.dist, target: V3.target.clone()}, t0: performance.now()} : null;
    if (V3.slot) { V3.slot.setAttribute('data-m3d-moving', to ? 'yes' : 'no'); }
    if (!to) { return; }
    var a = V3.move.from.az; while (a - to.az > Math.PI) { a -= 2 * Math.PI; } while (to.az - a > Math.PI) { a += 2 * Math.PI; } V3.move.from.az = a;
    var mine = V3.move, step = function (now) {
      if (V3.move !== mine || !V3.r) { return; }
      var u = Math.min(1, Math.max(0, (now - mine.t0) / 420)), e = u * u * (3 - 2 * u), f = mine.from;
      V3.az = f.az + (to.az - f.az) * e; V3.el = f.el + (to.el - f.el) * e; V3.dist = f.dist + (to.dist - f.dist) * e;
      V3.target = f.target.clone().lerp(to.target, e);
      if (u >= 1) { V3.move = null; if (V3.slot) { V3.slot.setAttribute('data-m3d-moving', 'no'); } } else { requestAnimationFrame(step); }
      m3dDraw();
    };
    requestAnimationFrame(step);
  }
  // the person turned or zoomed the model: none of the fixed views any more
  function m3dFreeView() {
    V3.touched = true; V3.view = 'free'; m3dMove(null);
    if (V3.slot) { V3.slot.setAttribute('data-m3d-view', 'free'); }
    m3dViewButtons();
  }
  function m3dViewButtons() {
    if (V3.slot) { V3.slot.querySelectorAll('[data-m3d-view-go]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-m3d-view-go') === V3.view ? 'true' : 'false'); }); }
  }
  function m3dZoom(f) { m3dFreeView(); V3.dist = Math.max(V3.home.dist * 0.15, Math.min(V3.home.dist * 2.5, V3.dist * f)); }
  function m3dHome(move) { m3dView('whole', move); }
  function m3dResize() {
    if (!V3.r || !V3.canvas || !V3.canvas.parentNode) { return; }
    var box = V3.canvas.parentNode.getBoundingClientRect(), w = Math.max(50, Math.round(box.width)), h = Math.max(50, Math.round(box.height));
    if (V3.sizeW === w && V3.sizeH === h) { return; }
    V3.sizeW = w; V3.sizeH = h;
    V3.r.setSize(w, h, false);
    V3.canvas.style.width = '100%'; V3.canvas.style.height = '100%';
    V3.cam.aspect = w / h; V3.cam.updateProjectionMatrix();
    if (V3.root && V3.home && V3.target && !V3.touched) { m3dView(V3.view || 'whole', false); }
  }
  function m3dDraw() {
    if (!V3.r || !V3.root || !V3.target || !V3.canvas.parentNode) { return; }
    m3dCamera();
    V3.r.render(V3.scene, V3.cam);
    m3dLabels();
    // what one drawing costs, for the tests (the shadow is drawn once, with the model)
    var i = V3.r.info.render, cost = i.triangles + ' ' + i.calls;
    if (V3.slot && cost !== V3.cost) { V3.cost = cost; V3.slot.setAttribute('data-m3d-cost', cost); }
  }

  // ------------------------------------------------------------------ the labels
  // One label at a time: the part under the pointer, else the selected place. It is written
  // outside the part, inside the picture, clear of the buttons and the band labels and, where it
  // can be, of the other parts; a thin line leads to the part. Each band on the strip has its
  // distance from the strip edge. Laid out again only when the view or the content changed
  function m3dProj(p) { var v = p.clone().project(V3.cam); return {x: (v.x + 1) / 2 * V3.sizeW, y: (1 - v.y) / 2 * V3.sizeH, z: v.z}; }
  function m3dRects(place) {
    return (V3.corners[place] || []).map(function (cs) {
      var r = {x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9};
      cs.forEach(function (c) { var q = m3dProj(c); r.x0 = Math.min(r.x0, q.x); r.x1 = Math.max(r.x1, q.x); r.y0 = Math.min(r.y0, q.y); r.y1 = Math.max(r.y1, q.y); });
      return r;
    });
  }
  function m3dOver(a, b, pad) {
    var w = Math.min(a.x1, b.x1 + pad) - Math.max(a.x0, b.x0 - pad), h = Math.min(a.y1, b.y1 + pad) - Math.max(a.y0, b.y0 - pad);
    return w > 0 && h > 0 ? w * h : 0;
  }
  function m3dLabels() {
    var lay = V3.slot && V3.slot.querySelector('.m3d-labels');
    if (!lay || !V3.corners || !V3.target) { return; }
    var w = V3.sizeW, h = V3.sizeH, pl = V3.hover && m3dPlace(V3.hover) ? V3.hover : V3.hi;
    var pins = V3.mode === 'mill' ? M.mill_places.places.filter(function (p) { return m3dTypical(p.id); }).map(function (p) { return p.id; }) : [];
    // a set-up result: the parts that are not within their limits carry the mark of their status
    var stat = V3.status && V3.by === 'limit' && !(V3.ov && V3.ov.pale) ? Object.keys(V3.status).filter(function (p) { return V3.status[p] && ['within', 'state'].indexOf(V3.status[p]) < 0 && V3.anchors[p]; }) : [];
    var key = [w, h, pl, V3.hi, V3.mode, V3.name, pins.join(), stat.map(function (p) { return p + V3.status[p]; }).join(), V3.coils.unwind ? Math.round(V3.coils.unwind.R * 50) + '/' + Math.round(V3.coils.rewind.R * 50) : '', V3.bandKey, V3.ovKey, V3.tags.map(function (t) { return t.text; }).join(), V3.az.toFixed(4), V3.el.toFixed(4), V3.dist.toFixed(3), V3.target.x.toFixed(3), V3.target.y.toFixed(3), V3.target.z.toFixed(3)].join('|');
    if (lay.getAttribute('data-key') === key) { return; }
    lay.setAttribute('data-key', key);
    var html = '', lines = '', taken = [], tools = V3.slot.querySelector('.m3d-tools');
    if (tools) { taken.push({x0: tools.offsetLeft - 4, y0: tools.offsetTop - 4, x1: tools.offsetLeft + tools.offsetWidth + 4, y1: tools.offsetTop + tools.offsetHeight + 4}); }
    var kb = V3.ov && V3.slot.querySelector('.m3d-key');
    if (kb) { taken.push({x0: 0, y0: 0, x1: kb.offsetLeft + kb.offsetWidth + 4, y1: kb.offsetTop + kb.offsetHeight + 4}); }
    function lead(x, y, r, cls) {
      var tx = Math.max(r.x0, Math.min(r.x1, x)), ty = Math.max(r.y0, Math.min(r.y1, y));
      lines += '<line class="' + cls + '" x1="' + tx.toFixed(1) + '" y1="' + ty.toFixed(1) + '" x2="' + x.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><circle class="' + cls + '" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="2.5"/>';
    }
    // the bands: in a row above the strip after the gap, or beside the coil when seen from above
    var bs = V3.bands && !(V3.ov && (V3.ov.kind === 'heat' || V3.ov.vals)) ? V3.bandAt.slice(0, 12) : [], d = V3.dims, T = window.THREE;
    if (bs.length) {
      var flat = V3.el > 1.1, st = flat ? {x: V3.run.xR, y: V3.run.yR + d.Rr} : {x: d.Sx, y: 0.01};
      var ed = [-d.W / 2, d.W / 2].map(function (z) { return m3dProj(new T.Vector3(st.x, st.y, d.zo + z)); });
      V3.slot.setAttribute('data-m3d-strip-edges', ed.map(function (q) { return q.x.toFixed(1) + ',' + q.y.toFixed(1); }).join(' '));
      var pts = bs.map(function (b) { var q = m3dProj(new T.Vector3(st.x, st.y, b.z)); return {b: b, x: q.x, y: q.y, z: q.z}; });
      pts = pts.filter(function (q) { return q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h; });
      var lh = 20, lw = function (q) { return 12 + 7.4 * (q.b.mm.toLocaleString('en-GB') + ' mm').length; }, last = -1e9;
      if (flat) {
        var cx = Math.max.apply(null, m3dRects('ironing').concat(m3dRects('rewind')).map(function (r) { return r.x1; }));
        pts.sort(function (a, b) { return a.y - b.y; }).forEach(function (q) { var y = Math.max(q.y, last + lh + 3); last = y; var x = Math.min(cx + 12, w - lw(q) - 4); q.r = {x0: x, y0: y - lh / 2, x1: x + lw(q), y1: y + lh / 2}; });
      } else {
        var top = Math.min.apply(null, m3dRects('rewind').slice(0, 1).concat(m3dRects('gauge').slice(0, 1)).map(function (r) { return r.y0; }).concat(ed.map(function (q) { return q.y; })));
        var yl = Math.max(4 + lh, top - 14);
        pts.sort(function (a, b) { return a.x - b.x; }).forEach(function (q) { var x = Math.max(q.x - lw(q) / 2, last + 5); last = x + lw(q); q.r = {x0: x, y0: yl - lh, x1: x + lw(q), y1: yl}; });
        var over = last - (w - 4); if (over > 0) { pts.forEach(function (q) { q.r.x0 -= over; q.r.x1 -= over; }); }
      }
      pts.forEach(function (q) {
        lead(q.x, q.y, q.r, 'b'); taken.push(q.r);
        html += '<span class="m3d-band" data-mm="' + q.b.mm + '" data-x="' + q.x.toFixed(1) + '" data-y="' + q.y.toFixed(1) + '" style="left:' + q.r.x0.toFixed(1) + 'px;top:' + q.r.y0.toFixed(1) + 'px;width:' + lw(q).toFixed(1) + 'px">' + esc(q.b.mm.toLocaleString('en-GB')) + ' mm</span>';
      });
    }
    if (V3.ov && V3.ov.vals) { html += m3dvalPlates(taken, lead); }
    m3dvTags().forEach(function (q) {
      var tw = 14 + 7.2 * q.text.length, r = {x0: Math.max(4, Math.min(w - tw - 4, q.x - tw / 2)), y0: Math.max(4, Math.min(h - 24, q.y + q.dy - 10))};
      r.x1 = r.x0 + tw; r.y1 = r.y0 + 20;
      for (var n = 0; n < 8 && taken.some(function (o) { return m3dOver(r, o, 2) > 0; }); n++) { r.y0 += q.dy < 0 ? -22 : 22; r.y1 = r.y0 + 20; if (r.y0 < 4) { r.y0 = 4; r.y1 = 24; r.x0 += tw / 2; r.x1 += tw / 2; } }
      lead(q.x, q.y, r, 'b'); taken.push(r);
      html += '<span class="m3d-band m3dv-tag" style="left:' + r.x0.toFixed(1) + 'px;top:' + r.y0.toFixed(1) + 'px;width:' + tw.toFixed(1) + 'px">' + esc(q.text) + '</span>';
    });
    pins.forEach(function (p) {
      var q = V3.anchors[p] && m3dProj(V3.anchors[p]);
      if (p !== V3.hi && q && q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h) { html += '<span class="m3d-pin" style="left:' + Math.round(q.x) + 'px;top:' + Math.round(q.y) + 'px">!</span>'; }
    });
    stat.forEach(function (p) {
      var q = m3dProj(V3.anchors[p]);
      if (p !== pl && q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h) {
        html += '<span class="m3d-stat" data-for="' + p + '" data-kind="' + V3.status[p] + '" style="left:' + Math.round(q.x) + 'px;top:' + Math.round(q.y) + 'px">' + m3dsMark(V3.status[p]) + '</span>';
      }
    });
    var P = pl && m3dPlace(pl), a = P && V3.anchors[pl] && m3dProj(V3.anchors[pl]);
    if (a && a.z < 1 && a.x > 0 && a.x < w && a.y > 0 && a.y < h) {
      html += '<span class="m3d-lab' + (pl === V3.hi ? ' on' : '') + '" data-for="' + pl + '">' + esc(P.label) + (pl === V3.hi && V3.name ? '<small>' + esc(V3.name) + '</small>' : V3.subs[pl] ? '<small>' + m3dsMark(V3.status[pl]) + ' ' + esc(V3.subs[pl]) + '</small>' : '') + '</span>';
    }
    lay.innerHTML = '<svg width="' + w + '" height="' + h + '" aria-hidden="true">' + lines + '</svg>' + html;
    var lab = lay.querySelector('.m3d-lab');
    if (!lab) { return; }
    var bw = lab.offsetWidth, bh = lab.offsetHeight, own = m3dRects(pl), rest = [], best = null, was = V3.labAt && V3.labAt.pl === pl ? V3.labAt : null;
    Object.keys(V3.corners).forEach(function (k) { if (k !== pl) { rest = rest.concat(m3dRects(k)); } });
    for (var y = 6; y <= h - bh - 6; y += 14) {
      for (var x = 6; x <= w - bw - 6; x += 18) {
        var r = {x0: x, y0: y, x1: x + bw, y1: y + bh}, c = 0;
        own.forEach(function (o) { c += m3dOver(r, o, 8) > 0 ? 4000 + m3dOver(r, o, 8) : 0; });
        taken.forEach(function (o) { c += m3dOver(r, o, 4) > 0 ? 9000 : 0; });
        rest.forEach(function (o) { c += Math.min(140, m3dOver(r, o, 0) * 0.04); });
        c += Math.hypot(Math.max(x - a.x, 0, a.x - x - bw), Math.max(y - a.y, 0, a.y - y - bh));
        if (was) { c += Math.min(40, 0.2 * Math.hypot(was.x - x, was.y - y)); }
        if (!best || c < best.c) { best = {c: c, x: x, y: y, r: r}; }
      }
    }
    if (!best) { lab.remove(); return; }
    V3.labAt = {pl: pl, x: best.x, y: best.y};
    lab.style.left = best.x + 'px'; lab.style.top = best.y + 'px';
    lines = ''; lead(a.x, a.y, best.r, pl === V3.hi ? 'on' : '');
    lay.querySelector('svg').insertAdjacentHTML('beforeend', lines);
    lab.setAttribute('data-part', own.map(function (o) { return [o.x0, o.y0, o.x1, o.y1].map(Math.round).join(','); }).join(' '));
  }
  // the animation of a result (rolls, coils and strip moving); none under reduced motion
  function m3dLoop() {
    if (V3.raf || !V3.playing) { return; }
    V3.last = performance.now();
    var step = function (now) {
      V3.raf = 0;
      if (!V3.playing || !V3.r || !V3.canvas.parentNode || (!V3.visible && V3.mode !== 'setup') || document.hidden) { return; }
      var real = Math.max(0, now - V3.last) / 1000, dt = Math.min(0.05, real); V3.last = now;
      // metres of the drawing a second: gentle and even for a cause, in step with the strip of a
      // coil played (which goes on out of view: its chart may be what is looked at)
      var v = V3.mode === 'setup' ? m3dsStep(Math.min(0.5, real)) : 0.5;
      V3.spin.forEach(function (s) { s.obj.rotation.z += s.w * dt * v; });
      m3dTicks(dt * v);
      if (!V3.move && V3.visible) { m3dDraw(); }
      V3.raf = requestAnimationFrame(step);
    };
    V3.raf = requestAnimationFrame(step);
  }
  function m3dStop() { if (V3.raf) { cancelAnimationFrame(V3.raf); V3.raf = 0; } }
  function m3dPlayButton() {
    var b = V3.slot && V3.slot.querySelector('[data-m3d-act="play"]');
    if (b) { b.textContent = V3.playing ? 'Pause' : 'Play'; b.setAttribute('aria-pressed', V3.playing ? 'false' : 'true'); }
    if (V3.slot) { V3.slot.setAttribute('data-m3d-playing', V3.playing ? 'yes' : 'no'); }
  }

  // ------------------------------------------------------------------ mounting into a view
  // after every drawing of the page (the observer below): the one canvas goes into the slot the
  // view has, the model is built again only when the sizes it is drawn from changed
  function m3dMount() {
    if (!V3.on) { return; }
    var slot = app.querySelector('.m3d[data-m3d]');
    if (!slot) { m3dStop(); V3.slot = null; return; }
    if (V3.failed) { m3dFailed(slot); return; }
    if (!window.THREE) {
      m3dLoad().then(function () { m3dMount(); }, function (err) { V3.failed = true; reportError('part', err, {part: 'The 3D view'}); m3dFailed(app.querySelector('.m3d[data-m3d]')); });
      return;
    }
    try { m3dMountNow(slot); } catch (err) { V3.failed = true; reportError('part', err, {part: 'The 3D view'}); m3dFailed(slot); }
  }
  function m3dFailed(slot) {
    if (!slot) { return; }
    slot.setAttribute('data-m3d-state', 'failed');
    var m = slot.querySelector('.m3d-msg'); if (m) { m.textContent = 'The 3D view could not be drawn here. The rest of the page is as without it.'; m.hidden = false; }
  }
  function m3dMountNow(slot) {
    if (!V3.r) { m3dCreate(); }
    var view = slot.querySelector('.m3d-view'), mode = slot.getAttribute('data-m3d');
    V3.slot = slot;
    // folded away (steps 1 and 2 above the questions): nothing is built or drawn until it is opened
    if (!view.getClientRects().length) { slot.setAttribute('data-m3d-state', 'shut'); m3dStop(); return; }
    if (V3.canvas.parentNode !== view) { view.appendChild(V3.canvas); V3.sizeW = 0; }
    if (V3.ro) { V3.ro.disconnect(); V3.ro.observe(view); if (slot.closest('.m3dcard')) { V3.ro.observe(slot.closest('.m3dcard')); } }
    if (V3.io) { V3.io.disconnect(); V3.io.observe(view); }
    var ask = m3dInput(mode), wait = mode === 'run', sum = ask || wait ? null : S.summary, own = wait ? V3.wait && V3.wait.answers : S.runAnswers;
    var get = !ask ? function (id) { var v = own && own.values ? own.values[id] : null; return v === undefined ? null : v; } : val;
    var d = m3dDims(get, sum ? sum.strip_view : null);
    if (mode === 'setup') { m3dsDims(d, sum); }
    var key = (ask ? 'ask' : mode) + '|' + JSON.stringify(d) + (sum ? '|' + (S.run && S.run.id) : '');
    var fresh = key !== V3.key;
    if (fresh) { V3.dims = d; m3dBuild(d); V3.key = key; }
    var newMode = mode !== V3.mode, kept = ask && m3dInput(V3.mode) && V3.touched;      // a model the person turned stays turned from step to step
    if (newMode) { V3.sel = null; V3.from = null; V3.selAlso = []; V3.entries = []; V3.hover = null; }
    V3.mode = mode;
    slot.setAttribute('data-m3d-idle', ['entry', 'exit'].map(function (s) { return s + ':' + d.idle[s].map(function (o) { return Math.round(o.mm); }).join('+'); }).join(' '));
    slot.setAttribute('data-m3d-lies', V3.run.lies);
    m3dResize();
    if (mode === 'result' || wait) {
      if (wait) { m3dShow(slot, m3dwData()); } else { m3dShow(slot, m3dShowCause(sum)); }
      if (V3.playState === undefined) { V3.playState = !m3dReduce(); }
      V3.playing = V3.playState;
    } else if (mode === 'setup') {
      m3dsMounted(slot);
    } else if (mode !== 'mill') {
      V3.playing = false; m3dqMounted(slot);
    } else {
      m3dShow(slot, {place: V3.sel});
      V3.playing = false;
      V3.entries = V3.sel ? m3dEntries(V3.sel) : [];
      m3dMarkForm(); m3dPaintSide();          // the marks need the form drawn: painted now
    }
    // a new model or another page starts from the whole line; a view the person chose or turned
    // stays when only the selection changes
    if (!V3.target || ((fresh || newMode) && !kept)) { m3dHome(); }
    slot.setAttribute('data-m3d-builds', V3.builds); slot.setAttribute('data-m3d-scenes', V3.made);
    slot.setAttribute('data-m3d-view', V3.view); slot.setAttribute('data-m3d-moving', V3.move ? 'yes' : 'no');
    m3dViewButtons(); V3.cost = null;
    slot.setAttribute('data-m3d-state', 'ready');
    var msg = slot.querySelector('.m3d-msg'); if (msg) { msg.hidden = true; }
    m3dPlayButton();
    m3dPin(); m3dStick(); m3dResize(); m3dColours(); m3dDraw();
    if (V3.playing) { m3dLoop(); } else { m3dStop(); }
  }
  if (window.MutationObserver) {
    new MutationObserver(function () { if (V3.on) { m3dMount(); } }).observe(app, {childList: true});
  }
  document.addEventListener('visibilitychange', function () { if (V3.on && V3.slot && !document.hidden && V3.playing) { m3dLoop(); } });
  // step 3: a changed answer may change a size or a mark (drawn again when it did)
  var m3dSoon = null;
  document.addEventListener('change', function (e) {
    if (!V3.on || S.view !== 'input' || !e.target.closest || !e.target.closest('#app')) { return; }
    clearTimeout(m3dSoon);
    m3dSoon = setTimeout(function () {
      if (!app.querySelector('.m3d[data-m3d="mill"]')) { return; }
      m3dMount(); m3dPaintSide();
    }, 350);
  });
  function m3dPaintSide() {
    var side = app.querySelector('.m3d[data-m3d="mill"] #m3d-side'), pl = app.querySelector('.m3d[data-m3d="mill"] .m3d-places');
    if (side) { var h = m3dSideMill(); if (side.innerHTML !== h) { side.innerHTML = h; } }
    if (pl) { m3dPutTags(pl, m3dPlaceButtons()); }
    m3dLabels();
  }

  // the tags drawn again; the one with the focus keeps it
  function m3dPutTags(box, h) {
    if (box.innerHTML === h) { return; }
    var f = document.activeElement, keep = f && box.contains(f) ? f.getAttribute('data-m3d-place') : null;
    box.innerHTML = h;
    var b = keep && box.querySelector('[data-m3d-place="' + keep + '"]'); if (b) { b.focus({preventScroll: true}); }
  }

  // ------------------------------------------------------------------ choosing a place (steps 1 to 3)
  // From the view (a tag, or the part in the picture): the place's questions are opened and marked, and
  // the form goes to the first of them; the focus stays on the tag. From the form (the question with the
  // focus): the place is lit, its tag marked and the panel shows it; the form is left alone.
  function m3dMarkForm() {
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
    V3.entries.forEach(function (e) { e.node.classList.add('m3d-here'); });
  }
  function m3dOpen(node) {
    var d = node;
    while (d) { if (d.tagName === 'DETAILS' && !d.open) { d.open = true; } d = d.parentElement ? d.parentElement.closest('details') : null; }
  }
  function m3dSelect(place, toggle) {
    if (/^val:/.test(place)) { m3dvalPick(place.slice(4)); return; }
    if (V3.mode === 'setup') { m3dsSelect(place, toggle); return; }
    if (!m3dInput(V3.mode)) { V3.hover = place; m3dColours(); m3dDraw(); return; }
    // the same tag again clears it; a place lit by a question is chosen, not cleared
    m3dSet(toggle && V3.sel === place && V3.from === 'view' ? null : place, 'view', []);
  }
  function m3dSet(place, from, also) {
    var mill = V3.mode === 'mill', view = from === 'view';
    clearTimeout(m3dAskT);
    V3.sel = place; V3.selAlso = also || []; V3.from = place ? from : null;
    V3.entries = !place ? [] : mill ? m3dEntries(place) : view ? m3dqEntries(place) : [];
    if (view) { V3.over = null; V3.entries.forEach(function (e) { m3dOpen(e.node); }); }
    m3dMarkForm();
    if (mill) {
      V3.hi = V3.sel;
      if (V3.slot) { V3.slot.setAttribute('data-m3d-place', V3.sel || ''); }
      m3dPaintSide(); m3dColours(); m3dDraw();
    } else { m3dqPaint(); m3dqLight(); }
    var side = V3.slot && V3.slot.querySelector('#m3d-side'); if (side) { side.scrollTop = 0; }
    if (!place) { V3.bring = null; return; }
    var p = m3dPlace(place), n = V3.entries.length;
    if (!view) { announceSoon('On the mill: ' + p.label + '.'); return; }
    var went = n > 0 && m3dBring(V3.entries[0].first);
    announce(p.label + ': ' + (!n ? 'no questions shown on this way in.' : (mill ? n + ' group' + (n === 1 ? '' : 's') + ' of questions opened in the form.' : n + ' question' + (n === 1 ? '' : 's') + ' in the form.') +
      (went ? ' The form is at: ' + V3.entries[0].title + m3dFirstWord(V3.entries[0]) : '')));
  }
  // a question inside a group is named after it
  function m3dFirstWord(e) { var id = e.first !== e.node && e.first.getAttribute('data-q'); return id && Q[id] ? ', ' + qWord(Q[id]) : ''; }
  // the room of the form beside or below the view, between the view and the run bar; null where the view
  // does not stay in sight while the page scrolls (a low or narrow window): the form is then not moved,
  // and the links of the panel lead to the questions
  function m3dRoom() {
    var s = V3.slot, form = s && s.parentNode.querySelector('.m3dform'), bar = app.querySelector('.runbar');
    if (!form || getComputedStyle(s).position !== 'sticky') { return null; }
    var a = s.getBoundingClientRect(), beside = a.left >= form.getBoundingClientRect().right - 1;
    var top = beside ? 0 : s.offsetHeight - m3dAway(), bottom = window.innerHeight - (bar ? bar.offsetHeight : 0);
    return bottom - top > 150 ? {top: top, bottom: bottom} : null;
  }
  function m3dFar(node, room) {
    var r = node.getBoundingClientRect(), free = room.bottom - room.top;
    return r.top - room.top - Math.max(12, Math.min(free * 0.25, (free - r.height) / 2));
  }
  // the form goes to a question: smoothly, or at once under reduced motion; what is in sight stays
  function m3dBring(node) {
    var room = m3dRoom(); if (!room) { return false; }
    var r = node.getBoundingClientRect(), mine = V3.bring = {node: node};
    if (r.top < room.top + 4 || r.bottom > room.bottom - 4) {
      window.scrollBy({top: m3dFar(node, room), behavior: m3dReduce() ? 'auto' : 'smooth'});
      // what opens or is drawn on the way can move what follows: once the page has come to rest the
      // place is put right, unless the person scrolled, typed or clicked meanwhile
      var at = null, left = 25;
      var rest = function () {
        var now = V3.bring === mine && app.contains(node) && m3dRoom(); if (!now) { return; }
        var y = window.scrollY; left -= 1;
        if (y !== at && left > 0) { at = y; setTimeout(rest, 100); return; }
        var off = m3dFar(node, now); if (Math.abs(off) > 2) { window.scrollBy({top: off, behavior: 'auto'}); }
      };
      setTimeout(rest, 500);
    }
    m3dFlash(node);
    return true;
  }
  ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(function (n) { document.addEventListener(n, function () { V3.bring = null; }, {capture: true, passive: true}); });
  function m3dFlash(node) {
    node.classList.remove('flash'); void node.offsetWidth; node.classList.add('flash');
    setTimeout(function () { node.classList.remove('flash'); }, 1700);
  }
  // where the view stays above the form (step 3: without its part colours, which scroll away): the
  // height it takes there; a question reached with Tab is scrolled clear of it
  function m3dAway() { var lg = V3.mode === 'mill' && V3.slot.querySelector('.m3d-legend'); return lg ? Math.round(lg.getBoundingClientRect().height) + 4 : 0; }
  function m3dStick() {
    var s = V3.slot, c = s && s.parentNode;
    if (!c || !c.classList.contains('m3dcols')) { return; }
    var up = m3dAway(), h = (s.offsetHeight - up + 10) + 'px';
    if (c.style.getPropertyValue('--m3stick') !== h) { c.style.setProperty('--m3stick', h); }
    if (c.style.getPropertyValue('--m3top') !== up + 'px') { c.style.setProperty('--m3top', up + 'px'); }
  }
  function m3dGo(i) {
    var e = V3.entries[i];
    if (!e) { return; }
    m3dOpen(e.first);
    var target = e.first;
    target.scrollIntoView({block: 'center'});
    m3dFlash(target);
    var f = target.tagName === 'DETAILS' ? target.querySelector('summary') : target.querySelector('input,select,button');
    // the place chosen stays chosen: its list is being gone through
    if (f) { V3.going = true; f.focus({preventScroll: true}); V3.going = false; }
  }

  // ------------------------------------------------------------------ the question with the focus shows its part
  // the place of a question of step 3: its own, or its group's
  function m3dPlaceOfQ(q) {
    var mp = M.mill_places, id = q.getAttribute('data-q'), det;
    if (mp.questions[id]) { return mp.questions[id]; }
    for (det = q.closest('details'); det; det = det.parentElement.closest('details')) {
      var g = det.getAttribute('data-group') || (det.getAttribute('data-more') || '').replace(/^fold_/, '');
      if (mp.groups[g]) { return mp.groups[g]; }
    }
    return mp.off.id;
  }
  // the place of what has the focus: a question, a control of a group, or the title of a fold (the
  // place most of its questions have; none for a fold of folds). null: nothing to show
  function m3dPlaceAt(n) {
    var mp = M.mill_places, q = n.closest('.q'), det = n.closest('details'), g;
    if (q) { return q.hasAttribute('data-q') ? m3dPlaceOfQ(q) : mp.off.id; }
    if (!det) { return null; }
    g = mp.groups[det.getAttribute('data-group') || (det.getAttribute('data-more') || '').replace(/^fold_/, '')];
    return g || (det.querySelector('details[data-group]') ? null : m3dMost(det, m3dPlaceOfQ));
  }
  function m3dMost(det, of) {
    var by = {}, best = null;
    det.querySelectorAll('.q[data-q]').forEach(function (q) { var p = of(q); by[p] = (by[p] || 0) + 1; if (!best || by[p] > by[best]) { best = p; } });
    return best;
  }
  var m3dAskT = null;
  function m3dAsked(e) {
    var n = e.target, live = V3.on && V3.slot && m3dInput(V3.mode) && !V3.going && n.closest;
    if (!live || !n.closest('.m3dform') || !app.contains(n)) { return; }
    var mode = V3.mode, got = mode === 'mill' ? {at: [m3dPlaceAt(n)]} : m3dqAt1(n), at = got && got.at;
    if (!at || !at[0]) { return; }
    clearTimeout(m3dAskT);
    // a group also asked under the place chosen: going through its list does not change the place
    if (V3.sel && (at.indexOf(V3.sel) >= 0 || V3.entries.some(function (x) { return x.also && x.node.contains(n); }))) {
      if (mode !== 'mill') { m3dAskT = setTimeout(m3dqLight, 160); }
      return;
    }
    // tabbing through the form quickly changes the picture once, where it stops
    m3dAskT = setTimeout(function () { if (V3.on && V3.mode === mode && V3.slot && app.contains(V3.slot)) { m3dSet(at[0], 'form', at.slice(1)); } }, 160);
  }
  document.addEventListener('focusin', m3dAsked, true);
  document.addEventListener('click', m3dAsked, true);
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3d-place],button[data-m3d-go],button[data-m3d-act],button[data-m3d-view-go]');
    if (!t || !V3.on) { return; }
    if (t.hasAttribute('data-m3d-place')) { m3dSelect(t.getAttribute('data-m3d-place'), true); return; }
    if (t.hasAttribute('data-m3d-go')) { m3dGo(Number(t.getAttribute('data-m3d-go'))); return; }
    var a = t.getAttribute('data-m3d-act');
    if (!V3.r) { return; }
    if (t.hasAttribute('data-m3d-view-go')) { m3dView(t.getAttribute('data-m3d-view-go'), true); }
    else if (a === 'in') { m3dZoom(0.8); }
    else if (a === 'out') { m3dZoom(1.25); }
    else if (a === 'reset') { m3dHome(true); }
    else if (a === 'play' && V3.mode === 'setup') { m3dsPlay(!V3.playing); }
    else if (a === 'play') { V3.playState = V3.playing = !V3.playing; m3dPlayButton(); if (V3.playing) { m3dLoop(); } else { m3dStop(); } }
    m3dDraw();
  });
  // hovering or focusing a place button lights that place on the model
  function m3dHover(place) { if (V3.hover === place) { return; } V3.hover = place; m3dColours(); m3dDraw(); }
  document.addEventListener('mouseover', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(t.getAttribute('data-m3d-place')); } });
  document.addEventListener('mouseout', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(null); } });
  document.addEventListener('focusin', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(t.getAttribute('data-m3d-place')); } });
  document.addEventListener('focusout', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(null); } });

  // ------------------------------------------------------------------ turning, zooming, picking
  function m3dPick(ev) {
    var T = window.THREE, rc = V3.canvas.getBoundingClientRect();
    var p = new T.Vector2((ev.clientX - rc.left) / rc.width * 2 - 1, -((ev.clientY - rc.top) / rc.height) * 2 + 1);
    V3.ray.setFromCamera(p, V3.cam);
    var hits = V3.ray.intersectObject(V3.root, true);
    for (var i = 0; i < hits.length; i++) {
      var o = hits[i].object;
      if (o.userData.noPick) { continue; }
      if (o.userData.val) { return 'val:' + o.userData.val; }
      while (o && !o.userData.place) { o = o.parent; }
      if (o) { return o.userData.place; }
    }
    return null;
  }
  function m3dEvents(cv) {
    cv.addEventListener('pointerdown', function (e) {
      V3.drag = {x: e.clientX, y: e.clientY, moved: false};
      try { cv.setPointerCapture(e.pointerId); } catch (err) { /* not captured */ }
    });
    cv.addEventListener('pointermove', function (e) {
      if (!V3.root) { return; }
      if (V3.drag) {
        var dx = e.clientX - V3.drag.x, dy = e.clientY - V3.drag.y;
        if (!V3.drag.moved && Math.abs(dx) + Math.abs(dy) < 4) { return; }
        V3.drag.moved = true; V3.drag.x = e.clientX; V3.drag.y = e.clientY;
        m3dFreeView(); V3.az -= dx * 0.008; V3.el = Math.max(-0.1, Math.min(1.5, V3.el + dy * 0.006));
        m3dDraw();
        return;
      }
      var p = m3dPick(e);
      cv.style.cursor = p ? 'pointer' : 'grab';
      m3dHover(p);
    });
    cv.addEventListener('pointerup', function (e) {
      var d = V3.drag; V3.drag = null;
      if (d && !d.moved) { var p = m3dPick(e); if (p) { m3dSelect(p, true); } }
    });
    cv.addEventListener('pointerleave', function () { if (!V3.drag) { m3dHover(null); } });
    // the wheel zooms only once the model was clicked (it has the focus): a page scrolled with the
    // pointer over the model goes on scrolling
    cv.addEventListener('wheel', function (e) {
      if (document.activeElement !== cv && !e.ctrlKey) { return; }
      e.preventDefault(); m3dZoom(e.deltaY > 0 ? 1.12 : 0.89); m3dDraw();
    }, {passive: false});
    cv.addEventListener('keydown', function (e) {
      var k = e.key, done = true;
      function turn(az, el) { m3dFreeView(); V3.az += az; V3.el = Math.max(-0.1, Math.min(1.5, V3.el + el)); }
      if (k === 'ArrowLeft') { turn(0.12, 0); } else if (k === 'ArrowRight') { turn(-0.12, 0); }
      else if (k === 'ArrowUp') { turn(0, 0.08); } else if (k === 'ArrowDown') { turn(0, -0.08); }
      else if (k === '+' || k === '=') { m3dZoom(0.85); } else if (k === '-' || k === '_') { m3dZoom(1.18); }
      else if (k === '0' || k === 'Home') { m3dHome(true); } else { done = false; }
      if (done) { e.preventDefault(); e.stopPropagation(); m3dDraw(); }
    });
  }
  // ------------------------------------------------------------------ the 3D view: a set-up result (issue 97, package 2)
  // The card "On the mill" of "Check a set-up": every part has the colour of the closest limit
  // among its rows on the pass chosen (band_plain.MILL_ROW_PLACES says which rows are a part's,
  // MILL_ROW_KINDS which kind is the worst), in the colours and with the marks of the table. The
  // pass chosen in the card is the pass of "Pass by pass" and the other way round; a part lists
  // its rows, each leading to the row in the table, and a row chosen there lights its part. With
  // "Along the coil" in the result its coil is played: a slider, the two coils at their sizes,
  // everything turning in step with the strip, and a marker on the chart of speed against time.
  // Every number shown is one of the result (between the ends of a phase: the straight line of the
  // chart, and the coil radius that the strip length gives). Uses V3 and the drawing of 06k_mill3d.js.
  var M3DS_PLAY_S = 25, M3DS_MIN = 0.1, M3DS_RUN = 2, M3DS_RMAX = 1.6;  // seconds for a coil; the least share of a phase; metres of the drawing a second at the top speed; the largest radius drawn
  function m3dsResult(sum) { return !!sum && sum.way_in === 'setup' && !!sum.setup_view && !!sum.setup_view.available && (sum.setup_view.passes || []).length > 0; }
  function m3dsLive() { return V3.on && V3.mode === 'setup' && V3.slot && app.contains(V3.slot) ? V3.slot : null; }
  function m3dsMark(kind) { return kind ? scMark(kind) : ''; }
  function m3dsRowMark(r) { return V3.on ? ' data-m3ds-row="' + esc(r.id || r.class_id) + '"' : ''; }
  // the pass shown: the one of "Pass by pass"
  function m3dsPass() {
    var v = S.summary.setup_view;
    function by(label) { return v.passes.filter(function (p) { return p.label === label; })[0]; }
    return by(S.setupPass) || by(v.default_pass) || v.passes[v.passes.length - 1];
  }

  // its name on a button: its own code where the table shows one, else its number in the route
  function m3dsName(p) { return p.pass_id && p.short.indexOf(p.pass_id) === 0 ? p.pass_id : String(S.summary.setup_view.passes.map(function (x) { return x.label; }).indexOf(p.label) + 1); }

  // ------------------------------------------------------------------ the rows of a part, the status of a part
  // all rows of a pass: those with a margin as the table shows them, then those the tool cannot
  // say more about (from the whole route; an older summary has none)
  function m3dsRows(p) {
    var v = S.summary.setup_view, out = [], seen = {}, rm = v.route_matrix;
    function put(r) { var id = r.id || r.class_id; if (!seen[id]) { seen[id] = true; out.push({id: id, name: r.name, kind: r.kind, value: r.value, limit: r.limit, margin: r.margin, text: r.text || ''}); } }
    p.groups.forEach(function (g) { g.rows.forEach(put); });
    if (p.is_last) { (v.route_rows || []).forEach(put); }
    if (rm && rm.rows) {
      var k = rm.columns.map(function (c) { return c.pass_id; }).indexOf(p.pass_id);
      rm.rows.forEach(function (r, i) { var c = k >= 0 && rm.cells[i][k]; if (c && !seen[r.id]) { put({id: r.id, name: r.name, kind: c.kind, text: c.text}); } });
    }
    return out;
  }
  function m3dsPlaces(id) { return M.mill_places.rows[id] || [M.mill_places.off.id]; }
  function m3dsRank(kind) { var ks = M.mill_places.row_kinds.map(function (k) { return k.id; }), i = ks.indexOf(kind); return i < 0 ? ks.length : i; }
  // {place: its rows, the worst first}
  function m3dsParts(p) {
    var by = {};
    m3dsRows(p).forEach(function (r) { m3dsPlaces(r.id).forEach(function (pl) { (by[pl] = by[pl] || []).push(r); }); });
    Object.keys(by).forEach(function (pl) { by[pl] = sortBy(by[pl], function (r) { return m3dsRank(r.kind); }, false); });
    return by;
  }
  // a part takes the kind of its worst row; one whose rows all say nothing is not in the answer
  function m3dsStatus(parts) {
    var out = {};
    Object.keys(parts).forEach(function (pl) { var k = parts[pl][0].kind; if (pl !== M.mill_places.off.id && m3dsRank(k) < M.mill_places.row_kinds.length) { out[pl] = k; } });
    return out;
  }
  function m3dsShow() {
    var parts = m3dsParts(m3dsPass()), st = m3dsStatus(parts), subs = {};
    Object.keys(parts).forEach(function (pl) { subs[pl] = KIND_SHORT[st[pl] || 'not_assessed'] + (st[pl] ? ': ' + parts[pl][0].name : ''); });
    return {place: V3.sel && V3.sel !== M.mill_places.off.id ? V3.sel : null, status: st, subs: subs, data: {'data-m3ds-pass': m3dsPass().label,
      'data-m3ds-status': Object.keys(st).sort().map(function (pl) { return pl + ':' + st[pl]; }).join(' '), 'data-m3ds-by': V3.by}};
  }

  // ------------------------------------------------------------------ the coil along its time
  function m3dsRuns() { var a = S.summary.along_coil_view; return a && a.available && !a.failed ? a.passes || [] : []; }
  function m3dsRun() { return m3dsRuns().filter(function (x) { return x.coils; })[0] || null; }
  function m3dsRunOf(label) { return m3dsRuns().filter(function (x) { return x.label === label && x.coils; })[0] || null; }
  // the scale of the slider: each phase has at least a small share, so that the short start and
  // end can be followed; the rest is shared by time. [{ph, u0, u1}], u from 0 to 1
  function m3dsTrack(coils) {
    var ph = coils.phases.filter(function (x) { return x.t1 > x.t0; }), total = 0, left = 1, big = 0;
    ph.forEach(function (x) { total += x.t1 - x.t0; });
    ph.forEach(function (x) { if ((x.t1 - x.t0) / total < M3DS_MIN) { left -= M3DS_MIN; } else { big += x.t1 - x.t0; } });
    var u = 0;
    return ph.map(function (x) {
      var s = (x.t1 - x.t0) / total < M3DS_MIN ? M3DS_MIN : left * (x.t1 - x.t0) / big, o = {ph: x, u0: u, u1: u + s}; u += s; return o;
    });
  }
  // the coil at u: the phase, the time, the exit speed and both radii
  function m3dsAt(coils, u) {
    var tr = m3dsTrack(coils), k = tr.filter(function (x) { return u > x.u1 + 1e-9; }).length, s = tr[Math.min(k, tr.length - 1)], p = s.ph;
    var f = Math.max(0, Math.min(1, (u - s.u0) / (s.u1 - s.u0))), sum = p.v0 + p.v1, len = sum > 0 ? (2 * p.v0 * f + (p.v1 - p.v0) * f * f) / sum : f;
    function rad(a, b) { return Math.sqrt(a * a + (b * b - a * a) * len); }
    return {id: p.id, name: p.name, t: p.t0 + f * (p.t1 - p.t0), v: p.v0 + f * (p.v1 - p.v0), unwind: rad(p.unwind0, p.unwind1), rewind: rad(p.rewind0, p.rewind1)};
  }
  function m3dsU(coils, t) {
    var tr = m3dsTrack(coils), k = tr.filter(function (x) { return t > x.ph.t1; }).length, s = tr[Math.min(k, tr.length - 1)];
    return s.u0 + (s.u1 - s.u0) * Math.max(0, Math.min(1, (t - s.ph.t0) / (s.ph.t1 - s.ph.t0)));
  }
  function m3dsTop(coils) { return Math.max.apply(null, coils.phases.map(function (x) { return Math.max(x.v0, x.v1); })) || 1; }
  // before it is first played the coil stands half way: both coils can be seen
  function m3dsPb() { if (!V3.pb) { V3.pb = {u: 0.5, first: true}; } return V3.pb; }
  function m3dsNow() { var r = m3dsRunOf(m3dsPass().label); return r ? m3dsAt(r.coils, m3dsPb().u) : null; }
  // the model is laid out for the largest coils of the run
  function m3dsDims(d, sum) {
    var r = m3dsRun(); d.coilK = 1;
    if (!r) { return; }
    var c = r.coils, Ru = Math.max.apply(null, c.phases.map(function (x) { return Math.max(x.unwind0, x.unwind1); })), Rr = Math.max.apply(null, c.phases.map(function (x) { return Math.max(x.rewind0, x.rewind1); }));
    d.coilK = Math.min(1, M3DS_RMAX / Math.max(Ru, Rr));
    d.Ru = Ru * d.coilK; d.Rr = Rr * d.coilK; d.cu = (c.unwind_core_m || Ru / 3) * d.coilK; d.cr = (c.rewind_core_m || Rr / 3) * d.coilK;
  }

  // ------------------------------------------------------------------ the words of the card
  function m3dsCard(sum) {
    if (!V3.on || !M.mill_places || !m3dsResult(sum)) { return ''; }
    // another result (or the first one): nothing selected, the coil at rest
    var rid = String(S.run && S.run.id);
    if (V3.mode !== 'setup' || V3.runId !== rid) { V3.runId = rid; V3.sel = null; V3.hover = null; V3.side = 'pass'; V3.pb = null; V3.playing = false; m3dvForget(); }
    return '<section class="card noprint m3dcard" id="onmill"><h2>On the mill</h2>' +
      '<p class="howto">How to read this: each part has the colour of its closest limit on the pass chosen. Select a part to see its rows.</p>' + m3dvalHow() +
      '<div class="m3d m3ds" data-m3d="setup" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the limits of one pass"><div data-m3ds-part="legend">' + m3dsLegend() + '</div>' +
      '<div class="m3d-grid"><div class="m3ds-bar" data-m3ds-part="bar">' + m3dsBar() + '</div>' + m3dStage(false) + '<div class="m3ds-play" data-m3ds-part="play">' + m3dsPlayRow() + '</div>' +
      '<div class="m3d-side" id="m3d-side" data-m3ds-part="side">' + m3dsSide() + '</div></div>' + m3dHonest(m3dWords().limits) + '</div></section>';
  }
  function m3dsBar() {
    var sel = m3dsPass(), w = m3dWords();
    return '<div class="m3ds-set" role="group" aria-label="Pass shown on the mill"><span class="lab2">Pass</span>' + S.summary.setup_view.passes.map(function (p) {
      var st = m3dsStatus(m3dsParts(p)), worst = Object.keys(st).map(function (k) { return st[k]; }).sort(function (a, b) { return m3dsRank(a) - m3dsRank(b); })[0], on = p.label === sel.label;
      return '<button type="button" class="m3d-pl' + (on ? ' cur' : '') + '" data-m3ds-pass="' + esc(p.label) + '" aria-pressed="' + (on ? 'true' : 'false') + '" title="' + esc(p.short + (worst ? ': worst part ' + KIND_SHORT[worst] : '')) + '">' +
        (worst ? '<span class="k-' + worst + ' m3ds-dot">' + scMark(worst) + '</span>' : '') + esc(m3dsName(p)) + '</button>';
    }).join('') + m3dvalRouteButton() + '</div><div class="m3ds-set m3ds-cols" role="group" aria-label="Colours of the parts"><span class="lab2">Colours</span>' + [['limit', w.by_limit], ['part', w.by_part]].map(function (x) {
      return '<button type="button" class="m3d-pl' + (V3.by === x[0] ? ' cur' : '') + '" data-m3ds-by="' + x[0] + '" aria-pressed="' + (V3.by === x[0] ? 'true' : 'false') + '">' + esc(x[1]) + '</button>';
    }).join('') + '</div>' + m3dvBar(S.summary);
  }
  function m3dsLegend() {
    if (V3.by === 'part') { return m3dLegend(false); }
    var w = m3dWords(), mp = M.mill_places;
    function item(token, id, label) { return '<li data-kind="' + id + '"><span class="m3d-sw' + (id === 'depends' ? ' m3d-striped' : '') + '" style="background-color:var(' + token + ')" aria-hidden="true"></span>' + (id === 'selected' || id === mp.neutral.id ? '' : scMark(id)) + esc(label) + '</li>'; }
    return '<details class="m3d-legend" data-m3d-legend="1"' + (V3.legend ? ' open' : '') + '><summary>' + esc(w.legend) + '</summary><ul>' +
      mp.row_kinds.map(function (k) { return item(k.token, k.id, k.label); }).join('') + item(mp.neutral.token, mp.neutral.id, mp.neutral.label) + item('--orange', 'selected', w.legend_selected) + '</ul></details>';
  }
  function m3dsSide() {
    if (V3.side === 'coil' && m3dsNow()) { return m3dsSideCoil(); }
    var p = m3dsPass(), parts = m3dsParts(p);
    return V3.side === 'part' && V3.sel ? m3dsSidePart(p, parts[V3.sel] || []) : m3dvPanel(S.summary) + (m3dvOn(S.summary) === 'values' ? '' : m3dsSidePass(p, parts));
  }
  // the pass: its parts, the worst first; those that say nothing in one line
  function m3dsSidePass(p, parts) {
    var st = m3dsStatus(parts), on = sortBy(Object.keys(st), function (pl) { return m3dsRank(st[pl]); }, false), off = M.mill_places.off;
    function btn(pl, label) { return '<button type="button" class="btn link" data-m3d-place="' + esc(pl) + '">' + esc(label) + '</button>'; }
    var none = Object.keys(parts).filter(function (pl) { return !st[pl] && pl !== off.id; });
    return '<h3>' + esc(p.pass_name) + '</h3><ul class="m3ds-rows">' + on.map(function (pl) {
      return '<li data-m3ds-part-of="' + pl + '" data-kind="' + st[pl] + '">' + chip(st[pl], KIND_SHORT[st[pl]]) + btn(pl, m3dPlace(pl).label) + '<span class="small soft">' + esc(parts[pl][0].name) + '</span></li>';
    }).join('') + '</ul>' + (none.length ? '<p class="small">Not assessed: ' + none.map(function (pl) { return btn(pl, m3dPlace(pl).label); }).join(', ') + '.</p>' : '') +
      (parts[off.id] ? '<p class="small">' + btn(off.id, off.label) + ': ' + parts[off.id].length + ' row' + (parts[off.id].length === 1 ? '' : 's') + '.</p>' : '');
  }
  function m3dsBack() { return '<p class="m3ds-back"><button type="button" class="btn link" data-m3ds-act="back">← All parts of this pass</button></p>'; }
  function m3dsSidePart(p, rows) {
    return m3dsBack() + '<h3>' + esc(m3dPlace(V3.sel).label) + '</h3><p class="small soft">' + esc(p.pass_name) + '</p>' + (rows.length ? '<ul class="m3ds-rows">' + rows.map(function (r) {
      return '<li data-m3ds-of="' + esc(r.id) + '" data-kind="' + esc(r.kind) + '">' + chip(r.kind, KIND_SHORT[r.kind] || r.kind) + '<button type="button" class="btn link" data-m3ds-go="' + esc(r.id) + '">' + esc(r.name) + '</button>' +
        '<span class="small">' + (r.value ? '<b>' + esc(r.value) + '</b> against ' + esc(r.limit) + (r.margin ? '; ' + esc(r.margin) : '') : esc(r.text || r.limit || '')) + '</span></li>';
    }).join('') + '</ul>' : '<p class="small">No row of the check is about this part.</p>');
  }
  function m3dsClock(t) { return t < 100 ? Math.round(t) + ' s' : sig(t / 60, 3) + ' min'; }
  function m3dsDia(r) { return (2 * r).toFixed(2) + ' m'; }
  function m3dsReads(n, end) {
    return [['Time', (n.t < 100 ? m3dsClock(n.t) : m3dsClock(n.t).replace(' min', '')) + ' of ' + m3dsClock(end)], ['Strip speed', sig(n.v, 2) + ' m/s (' + sig(n.v * 60, 2) + ' m/min)'],
      ['Unwind coil', m3dsDia(n.unwind) + ' across'], ['Rewind coil', m3dsDia(n.rewind) + ' across']];
  }
  function m3dsEnd(run) { var ph = run.coils.phases; return ph[ph.length - 1].t1; }
  function m3dsSideCoil() {
    var run = m3dsRunOf(m3dsPass().label), n = m3dsNow(), end = m3dsEnd(run), by = M.mill_places.along_phases;
    var lines = run.lines.filter(function (l) { return !by[l.id] || by[l.id].indexOf(n.id) >= 0; });
    return m3dsBack() + '<h3>' + esc(cap(n.name)) + '</h3><dl class="m3ds-dl">' + m3dsReads(n, end).map(function (x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') + '</dl>' +
      '<p class="small soft">' + esc(m3dWords().compressed) + '</p><ul class="m3ds-rows">' + lines.map(function (l) { return '<li data-m3ds-line-of="' + esc(l.id) + '" data-kind="' + esc(l.kind) + '">' + chip(l.kind, l.words) + '<button type="button" class="btn link" data-m3ds-line="' + esc(l.id) + '">' + esc(l.title) + '</button></li>'; }).join('') + '</ul>';
  }
  function m3dsSay(n) { return cap(n.name) + ', ' + m3dsClock(n.t); }
  function m3dsPlayRow() {
    var runs = m3dsRuns(), run = m3dsRun(), p = m3dsPass();
    if (!run) { return runs.some(function (x) { return x.coils === undefined; }) ? '<p class="small soft">' + esc(m3dWords().no_coils) + '</p>' : ''; }
    if (!m3dsRunOf(p.label)) {
      return '<p class="small">Along the coil was run for ' + esc(run.short) + ', not for this pass. <button type="button" class="btn link" data-m3ds-pass="' + esc(run.label) + '">Show ' + esc(run.short) + '</button></p>';
    }
    var c = m3dsRunOf(p.label).coils, top = m3dsTop(c), n = m3dsNow(), tr = m3dsTrack(c);
    var pts = tr.map(function (s) { return [[s.u0, s.ph.v0], [s.u1, s.ph.v1]].map(function (a) { return (a[0] * 1000).toFixed(1) + ' ' + (22 - 19 * a[1] / top).toFixed(1); }).join('L'); }).join('L');
    return '<button type="button" class="btn" data-m3d-act="play" aria-pressed="' + (V3.playing ? 'false' : 'true') + '">' + (V3.playing ? 'Pause' : 'Play') + '</button><div class="m3ds-track"><svg viewBox="0 0 1000 24" preserveAspectRatio="none" aria-hidden="true"><path class="a" d="M0 24L' + pts + 'L1000 24z"/><path class="l" d="M' + pts + '"/></svg>' +
      '<input type="range" min="0" max="1000" step="5" id="m3ds-time" data-m3ds-time="1" aria-label="Time along the coil" aria-valuetext="' + esc(m3dsSay(n)) + '" value="' + Math.round(m3dsPb().u * 1000) + '"></div><output class="m3ds-out" for="m3ds-time">' + esc(m3dsSay(n)) + '</output>';
  }

  // ------------------------------------------------------------------ drawing the state
  // a piece of the card, drawn again only when its key (else its words) changed
  function m3dsPut(part, html, key) {
    var el = V3.slot && V3.slot.querySelector('[data-m3ds-part="' + part + '"]');
    key = key || html;
    if (!el || el.m3dsKey === key) { return; }
    var act = document.activeElement, sel = null;
    if (act && el.contains(act)) { ['data-m3ds-pass', 'data-m3ds-by', 'data-m3dv', 'data-m3d-place', 'data-m3ds-line', 'data-m3ds-go', 'data-m3ds-act', 'data-m3dval', 'data-m3dval-route'].forEach(function (a) { if (!sel && act.hasAttribute(a)) { sel = '[' + a + '="' + act.getAttribute(a).replace(/["\\]/g, '\\$&') + '"]'; } }); }
    el.innerHTML = html; el.m3dsKey = key;
    var f = sel && (el.querySelector(sel) || el.querySelector('button'));
    if (f) { f.focus({preventScroll: true}); }
  }
  // the row of the slider stays while its pass does (it may be under the pointer); m3dsTime sets it
  function m3dsPlayKey() { return 'pass ' + m3dsPass().label; }
  // the panel; the coil's: only its numbers change within a phase, so that a link can be clicked
  function m3dsPutSide() {
    var n = V3.side === 'coil' ? m3dsNow() : null;
    m3dsPut('side', m3dsSide(), n ? 'coil ' + n.id : null);
    if (n) {
      var dd = V3.slot.querySelectorAll('.m3ds-dl dd');
      m3dsReads(n, m3dsEnd(m3dsRunOf(m3dsPass().label))).forEach(function (x, i) { if (dd[i].textContent !== x[1]) { dd[i].textContent = x[1]; } });
    }
  }
  // everything the card says, after the pass, the selection or the colours changed
  function m3dsPaint() {
    var slot = m3dsLive();
    if (!slot) { return; }
    m3dShow(slot, m3dsShow());
    m3dsPut('bar', m3dsBar()); m3dsPut('legend', m3dsLegend()); m3dsPut('play', m3dsPlayRow(), m3dsPlayKey()); m3dsPutSide();
    m3dsHere(); m3dsTime(); m3dPlayButton(); m3dColours(); m3dDraw(); m3dPin();
  }
  // the rows of the selected part marked in the table
  function m3dsHere() {
    var sel = V3.sel;
    app.querySelectorAll('#setup-table [data-m3ds-row]').forEach(function (n) { n.classList.toggle('m3ds-here', !!sel && m3dsPlaces(n.getAttribute('data-m3ds-row')).indexOf(sel) >= 0); });
  }
  // the coil at the time of the slider: the model, the slider, the panel, the marker on the chart
  function m3dsTime() {
    var slot = V3.slot, n = m3dsNow(), d = V3.dims, k = d.coilK || 1;
    if (n) { m3dCoils(n.unwind * k, n.rewind * k); } else { m3dCoils(d.Ru, d.Rr); }
    [['phase', n && n.id], ['time', n && n.t.toFixed(1)], ['speed', n && n.v.toFixed(3)], ['unwind', n && n.unwind.toFixed(4)], ['rewind', n && n.rewind.toFixed(4)]].forEach(function (x) {
      if (n) { slot.setAttribute('data-m3ds-' + x[0], x[1]); } else { slot.removeAttribute('data-m3ds-' + x[0]); }
    });
    var s = slot.querySelector('#m3ds-time'), o = slot.querySelector('.m3ds-out');
    if (n && s) {
      var w = m3dsSay(n);
      s.value = String(Math.round(m3dsPb().u * 1000)); s.setAttribute('aria-valuetext', w);
      if (o.textContent !== w) { o.textContent = w; }
    }
    Object.keys(EC.reg).forEach(function (id) { m3dsMarker(EC.reg[id]); });
  }
  function m3dsMounted(slot) {
    slot.querySelector('[data-m3ds-part="play"]').m3dsKey = m3dsPlayKey();      // as the card just drew it
    m3dShow(slot, m3dsShow());
    m3dsHere(); m3dsTime();
  }
  // the table was drawn again: its pass may be another one
  function m3dsTable() {
    if (!m3dsLive()) { return; }
    if (V3.slot.getAttribute('data-m3ds-pass') !== m3dsPass().label) { m3dsOther(); }
    m3dsPaint();
  }
  function m3dsOther() { V3.playing = false; m3dStop(); if (V3.side === 'coil') { V3.side = V3.sel ? 'part' : 'pass'; } }
  function m3dsToPass(label) {
    if (label === m3dsPass().label) { return; }
    m3dsOther(); pickPassTab(label);
    tableRedraw('limits', null);             // draws "Pass by pass" and, through m3dsTable, the card
    m3dsPaint();
  }

  // ------------------------------------------------------------------ playing, seeking
  function m3dsPlay(on) {
    var b = m3dsPb();
    if (!m3dsNow()) { return; }
    if (on && (b.first || b.u >= 1)) { b.u = 0; }
    b.first = false; V3.playing = on;
    if (on) { V3.side = 'coil'; V3.sel = null; }
    m3dsPaint();
    if (on) { m3dLoop(); } else { m3dStop(); }
  }
  // one step of the playing: how far everything moves now, in metres of the drawing a second
  function m3dsStep(dt) {
    var run = m3dsRunOf(m3dsPass().label), b = m3dsPb();
    if (!run) { V3.playing = false; return 0; }
    b.u = Math.min(1, b.u + dt / M3DS_PLAY_S);
    if (b.u >= 1) { V3.playing = false; m3dPlayButton(); }
    m3dsTime();
    // the words follow ten times a second: enough to be read
    var now = performance.now();
    if (V3.side === 'coil' && (!V3.playing || now - (b.said || 0) > 100)) { b.said = now; m3dsPutSide(); }
    return M3DS_RUN * m3dsAt(run.coils, b.u).v / m3dsTop(run.coils);
  }
  function m3dsSeek(u) {
    var b = m3dsPb(), was = V3.sel;
    b.u = Math.max(0, Math.min(1, u)); b.first = false; V3.side = 'coil'; V3.sel = null;
    if (was) { m3dsPaint(); return; }
    m3dsTime(); m3dsPutSide(); m3dDraw();
  }
  document.addEventListener('input', function (e) { if (e.target.getAttribute && e.target.getAttribute('data-m3ds-time') && m3dsLive()) { m3dsSeek(Number(e.target.value) / 1000); } });

  // ------------------------------------------------------------------ the marker on the chart of speed against time
  // the pass of "Along the coil" whose time chart this is, when its coil can be played
  function m3dsChartRun(r) {
    if (!V3.on || !S.summary || !m3dsResult(S.summary)) { return null; }
    var hit = /^along-(\d+)-timeline$/.exec(r.id), run = hit && m3dsRuns()[Number(hit[1])];
    return run && run.coils ? run : null;
  }
  // called at every drawing of a chart (06g_echarts.js), so after a zoom and a resize; while a
  // zoomed chart is dragged the line follows; a click on the chart moves the slider
  function m3dsChart(r) {
    if (!m3dsChartRun(r)) { return; }
    if (r.m3ds) { m3dsMarker(r); return; }
    r.m3ds = true;
    m3dsMarker(r);
    r.inst.getZr().on('mousemove', function () { if (S.ix.zoom[r.id]) { m3dsMarker(r); } });
    r.inst.getZr().on('click', function (e) {
      var run = m3dsChartRun(r), at = [e.offsetX, e.offsetY];
      if (!run || !m3dsLive() || !r.inst.containPixel({gridIndex: 0}, at)) { return; }
      m3dsToPass(run.label);
      m3dsSeek(m3dsU(run.coils, r.inst.convertFromPixel({xAxisIndex: 0}, at[0])));
    });
  }
  function m3dsMarker(r) {
    if (!r.m3ds) { return; }
    var run = m3dsChartRun(r), ln = r.el.querySelector('.m3ds-now'), n = run && run.label === m3dsPass().label ? m3dsNow() : null, g = r.model.grid0;
    var x = n ? r.inst.convertToPixel({xAxisIndex: 0}, n.t) : NaN, y0 = g.top, y1 = r.h - g.bottom;
    if (!isNum(x) || !r.inst.containPixel({gridIndex: 0}, [x, (y0 + y1) / 2])) { if (ln) { ln.hidden = true; } return; }
    if (!ln) { ln = document.createElement('div'); ln.className = 'm3ds-now noprint'; ln.setAttribute('aria-hidden', 'true'); r.el.appendChild(ln); }
    ln.hidden = false; ln.style.left = x.toFixed(1) + 'px'; ln.style.top = y0 + 'px'; ln.style.height = (y1 - y0) + 'px';
    ln.setAttribute('data-t', n.t.toFixed(1));
  }

  // ------------------------------------------------------------------ choosing a part, a row
  function m3dsSelect(place, toggle) {
    V3.sel = toggle && V3.sel === place && V3.side === 'part' ? null : place;
    V3.side = V3.sel ? 'part' : 'pass';
    m3dsPaint();
    if (V3.sel) { var n = (m3dsParts(m3dsPass())[V3.sel] || []).length; announce(m3dPlace(V3.sel).label + ': ' + n + ' row' + (n === 1 ? '' : 's') + ' of the check.'); }
  }
  // from the panel to the row in the table (a filter of the table that hides it is taken off)
  function m3dsGo(id) {
    var q = '"' + id.replace(/["\\]/g, '\\$&') + '"';
    function find() { return app.querySelector('#setup-table [data-m3ds-row=' + q + ']') || app.querySelector('#setup-table tr[data-row=' + q + ']'); }
    var el = find();
    if (!el) { tst('limits').filter = {}; tableRedraw('limits', null); el = find(); }
    if (!el) { announce('This row is not in the table as shown.'); return; }
    var f = el.querySelector('td[data-col="' + String(m3dsPass().pass_id).replace(/["\\]/g, '\\$&') + '"] .mark') || el.querySelector('.mark') || el.querySelector('summary');
    m3dsReveal(el, f);
  }
  function m3dsReveal(el, f) {
    el.scrollIntoView({block: 'center'});
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    if (f) { f.focus({preventScroll: true}); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-m3ds-pass],button[data-m3ds-by],[data-m3ds-go],[data-m3ds-line],[data-m3ds-act]');
    if (!t || t === V3.slot || !m3dsLive()) { return; }
    if (t.hasAttribute('data-m3ds-pass')) { m3dsToPass(t.getAttribute('data-m3ds-pass')); }
    else if (t.hasAttribute('data-m3ds-by')) { V3.by = t.getAttribute('data-m3ds-by'); m3dsPaint(); }
    else if (t.hasAttribute('data-m3ds-go')) { m3dsGo(t.getAttribute('data-m3ds-go')); }
    else if (t.hasAttribute('data-m3ds-line')) {
      var li = app.querySelector('#along-coil [data-line="' + t.getAttribute('data-m3ds-line') + '"]');
      if (li) { li.querySelector('details').open = true; m3dsReveal(li, li.querySelector('summary')); }
    }
    else { V3.sel = null; V3.side = 'pass'; m3dsPaint(); }
  });
  // a row of the table clicked, or reached with the keyboard, lights its part
  ['click', 'focusin'].forEach(function (type) {
    document.addEventListener(type, function (e) {
      var t = e.target.closest && m3dsLive() && e.target.closest('#setup-table [data-m3ds-row],#setup-table tr[data-row]');
      if (!t) { return; }
      var pls = m3dsPlaces(t.getAttribute('data-m3ds-row') || t.getAttribute('data-row'));
      if (V3.side === 'part' && pls.indexOf(V3.sel) >= 0) { return; }
      m3dsSelect(pls[0], false);
    });
  });
  // ------------------------------------------------------------------ output and drive energy
  // issue 95 rank 7: computed figures after the strip break indicators, and the strip outside
  // the thickness tolerance in "Along the coil". No mark, no count, no filter, no sort, not in
  // the copied rows or the CSV. Hidden while the table shows one kind of limit row only.
  function outputOf(v) { return v.output_energy && !limitsFiltered() ? v.output_energy : null; }
  function figTable(head, rows) {
    return '<div class="actabw"><table class="actab figtab"><thead><tr>' + head.map(function (t, i) { return '<th scope="col"' + (i ? ' class="fg"' : '') + '>' + esc(t) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) {
        return '<tr' + (r.route ? ' class="rt"' : '') + ' data-fig="' + esc(r.route ? 'route' : r.pass_id || r.id) + '">' + r.cells.map(function (c, i) {
          return i ? '<td class="fg" data-label="' + esc(head[i]) + '">' + esc(c) + '</td>' : '<th scope="row">' + esc(c) + '</th>';
        }).join('') + '</tr>';
      }).join('') + '</tbody></table></div>';
  }
  function figNotes(notes, source) {      // issue 88, family 5: under a fold
    return '<details class="rdet"><summary>details</summary><ul class="small soft">' + notes.concat(source ? [source] : []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  function outputHtml(b, rows, notes, anchor) {
    return '<div class="figs" data-figs="output"><h4 class="grp"' + (anchor ? ' id="output-energy"' : '') + '>' + esc(b.title) + '</h4>' +
      (b.available ? '<p class="small soft">' + esc(b.statement) + '</p><p class="fkey"><b>' + esc(b.drives_only) + '</b></p>' + figTable(b.head, rows) + (notes ? figNotes(b.notes, b.source_line) : '')
        : '<p class="small soft">' + esc(b.reason) + '</p>') + '</div>';
  }
  function outputRouteHtml(v) {
    var b = outputOf(v);
    return b ? outputHtml(b, b.rows, true, true) : '';
  }
  // the pass on show; the notes are under the whole-route table where the card shows that too
  function outputPassHtml(v, p) {
    var b = outputOf(v);
    if (!b) { return ''; }
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    if (!b.available) { return alone ? outputHtml(b, [], false, true) : ''; }
    var mine = b.rows.filter(function (r) { return r.pass_id === p.pass_id; });
    return mine.length ? outputHtml(b, mine, alone, alone) : '';
  }
  // in "Along the coil": the strip outside the tolerance at head and tail
  function offGaugeHtml(v) {
    var b = v.off_gauge;
    if (!b) { return ''; }
    return '<div class="figs" data-figs="off-gauge"><h3 class="acch">' + esc(b.title) + '</h3>' + (!b.available ? '<p class="small soft">' + esc(b.reason) + '</p>' :
      '<p class="fkey">' + esc(b.statement) + '</p>' + b.passes.map(function (p) {
        return '<p' + (p.assessed ? ' class="small"' : '') + '>' + esc(p.short || p.text) + '</p>' + (p.short ? '<details class="rdet"><summary>details</summary><p>' + esc(p.text) + '</p></details>' : '') + (p.assessed ? figTable(p.head, p.rows) : '');
      }).join('') + (b.notes.length ? figNotes(b.notes, b.source_line) : '')) + '</div>';
  }
  // ------------------------------------------------------------------ after the mill
  // issue 95 rank 9: "Surface for coating" (battery foil) and "After the mill: final anneal" (a
  // product annealed after the last pass; the short form for a partly annealed temper), after
  // output and drive energy. Published figures: no mark, no count, no filter, no sort, not in the
  // copied rows or the CSV. Hidden while the table shows one kind of limit row only.
  function readLines(ls) {
    return '<ul>' + ls.map(function (l) {
      var ps = l.parts || [l.text];                       // a long line in several, its source last
      return ps.map(function (t, i) { return '<li' + (i ? '' : ' data-line="' + esc(l.id) + '"') + '>' + esc(t) + (i === ps.length - 1 ? ' <span class="soft">(' + esc(l.read) + ')</span>' : '') + '</li>'; }).join('');
    }).join('') + '</ul>';
  }
  function afterMillFold(b, notes) {
    return '<details class="rdet"><summary>details</summary>' + notes.concat([b.source_line]).map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</details>';
  }
  function afterMillPart(kind, b, body) {
    return '<div class="figs after" data-figs="' + kind + '"><h4 class="grp">' + esc(b.title) + '</h4>' + (b.available ? body() : '<p class="small soft">' + esc(b.reason) + '</p>') + '</div>';
  }
  function coatingHtml(b) {
    return afterMillPart('coating', b, function () {
      return '<p class="small soft">' + esc(b.statement) + '</p><p class="fkey"><b>' + esc(b.requirement) + '</b> ' + esc(b.no_prediction) + '</p>' +
        (b.answers ? '<p data-line="answers">' + esc(b.answers) + '</p>' : '') +
        '<p data-line="roughness">' + esc(b.roughness_first || b.roughness) + '</p>' +
        (b.roughness_hint ? '<p data-line="hint"><b>' + esc(b.roughness_hint) + '</b></p>' : '') +
        // issue 88, family 5: what is published to move it, and the roughness in full, folded
        '<details class="rdet" data-more-line="movers"><summary>What is published on it</summary><p>' + esc(b.lead) + '</p>' + readLines(b.lines) +
        b.notes.map(function (t) { return '<p class="small soft">' + esc(t) + '</p>'; }).join('') + '</details>' +
        '<details class="rdet" data-more-line="roughness"><summary>More on the roughness</summary>' + (b.roughness_more ? '<p>' + esc(b.roughness_more) + '</p>' : '') +
        (b.roughness_notes.length ? '<ul class="small soft">' + b.roughness_notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
        (b.roughness_reference ? '<p class="small soft" data-line="reference">' + esc(b.roughness_reference) + '</p>' : '') +
        '<p class="small soft">' + esc(b.source_line) + '</p></details>';
    });
  }
  function annealHtml(b) {
    return afterMillPart('anneal', b, function () {
      return '<p class="fkey"><b>' + esc(b.caveat) + '</b></p><p class="small soft">' + esc(b.why) + '</p><p data-line="range">' + esc(b.range) + '</p>' +
        (b.doubled ? '<p data-line="doubled">' + esc(b.doubled) + '</p>' : '') +
        (b.beside.length ? '<ul data-line="beside">' + b.beside.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
        (b.rule ? '<p data-line="rule">' + esc(b.rule) + '</p>' : '') + '<p>Published beside it:</p>' + readLines(b.lines) + afterMillFold(b, b.notes);
    });
  }
  function afterMillHtml(v) {
    if (limitsFiltered()) { return ''; }
    return (v.surface_for_coating ? coatingHtml(v.surface_for_coating) : '') + (v.final_anneal ? annealHtml(v.final_anneal) : '');
  }
  // with the last pass where the card shows the passes alone (else it is under the route's table)
  function afterMillPassHtml(v, p) {
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    return p.is_last && alone ? afterMillHtml(v) : '';
  }
  // ------------------------------------------------------------------ the 3D view: what the model computed, drawn on the mill (issue 97, package 3)
  // The control "Show" of the card "On the mill": one overlay at a time, or none. Each draws numbers
  // the result holds (summary.strip_view.mill3d of a cause result, mill3d of a pass of a set-up check;
  // band_plain._mill3d_view and _mill3d_pass) on the part they belong to, with its scale in the key on
  // the picture and in the panel; where the result has none the button says why instead. A cause
  // result: the roll's temperature along the barrel under the sprays (heat), the flatness across the
  // width on the exit strip (flat), the spacing of the marks along the strip (marks). A set-up
  // result: the flatness of the pass as waves (flat), the roll stack shaking (chatter).
  var M3DV_VIEWS = {exit: {az: 0.5, el: 0.42, parts: ['gap', 'gauge', 'shapemeter', 'exit_rolls']},
    rolls: {az: -1.0, el: 0.3, parts: ['work_rolls']}};       // views only an overlay goes to
  var M3DV_GO = {heat: 'rolls', flat: 'exit', marks: 'whole', chatter: 'stand'};
  var M3DV_HIGH = 0.15, M3DV_WAVE = 0.24, M3DV_HZ = 1.5, M3DV_SHAKE = 0.07;  // metres of the drawing: the highest place, the length of a wave; the slowed shake a second, its opening
  function m3dvIds(sum) { return sum.fault_kind ? ((sum.fault_view || {}).mill_values ? ['values'] : []).concat(Object.keys((sum.fault_view || {}).mill3d || {})) : m3dsResult(sum) ? ['values', 'flat', 'chatter'] : ['values', 'heat', 'flat', 'marks']; }
  function m3dvName(sum, id) { return m3dWords()[id === 'flat' && m3dsResult(sum) ? 'waves' : id]; }
  function m3dvData(sum, id) {
    if (id === 'values') { return (m3dsResult(sum) ? m3dsPass() : (sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill_values || {available: false, reason: m3dWords().show_old}; }
    var d = m3dsResult(sum) ? m3dsPass().mill3d : ((sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill3d;
    return d && d[id] || {available: false, reason: m3dWords().show_old};
  }
  // the overlay drawn now: the one asked for, where this result (this pass) has its numbers
  function m3dvOn(sum) { return V3.show && m3dvIds(sum).indexOf(V3.show) >= 0 && m3dvData(sum, V3.show).available ? V3.show : ''; }
  function m3dvForget() { V3.show = ''; V3.why = ''; V3.val = ''; m3dvalStop(); }

  // ------------------------------------------------------------------ the control and the panel
  function m3dvBar(sum) {
    if (!m3dvIds(sum).length) { return ''; }
    var on = m3dvOn(sum);
    function b(id, label, d) {
      return '<button type="button" class="m3d-pl' + (on === id ? ' cur' : '') + '" data-m3dv="' + id + '" aria-pressed="' + (on === id ? 'true' : 'false') + '"' +
        (d.available ? '' : ' aria-disabled="true" title="' + esc(d.reason) + '"') + '>' + esc(label) + '</button>';
    }
    return '<div class="m3ds-set" role="group" aria-label="What the model computed, drawn on the mill"><span class="lab2">' + esc(m3dWords().show) + '</span>' + b('', m3dWords().show_none, {available: true}) +
      m3dvIds(sum).map(function (id) { return b(id, m3dvName(sum, id), m3dvData(sum, id)); }).join('') + '</div>' + m3dvalLegend(sum);
  }
  function m3dvList(rows) { return '<dl class="m3ds-dl">' + rows.filter(Boolean).map(function (x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') + '</dl>'; }
  // the words of what is drawn, or why it is not
  function m3dvPanel(sum) {
    var on = m3dvOn(sum), id = on || (V3.why && m3dvIds(sum).indexOf(V3.why) >= 0 && !m3dvData(sum, V3.why).available ? V3.why : ''), h;
    if (!id) { return ''; }
    if (!on) {
      var d = m3dvData(sum, id), cp = d.case_pass_only && S.summary.setup_view.passes.filter(function (p) { return p.is_case_pass; })[0];
      h = '<p>' + esc(d.reason) + (cp ? ' <button type="button" class="btn link" data-m3ds-pass="' + esc(cp.label) + '">Show ' + esc(cp.short) + '</button>' : '') + '</p>';
    } else { h = M3DV_WORDS[m3dsResult(sum) && id === 'flat' ? 'waves' : id](sum, m3dvData(sum, id)) + '<p class="small soft">' + esc(m3dWords().show_model) + '</p>'; }
    return '<div class="m3dv-panel" data-m3dv-panel="' + id + '"><h3>' + esc(m3dvName(sum, id)) + '</h3>' + h + '</div>';
  }
  function m3dvSigned(x) { return (x > 0 ? '+' : x < 0 ? '−' : '') + sig(Math.abs(x), 3); }
  function m3dvTop(ys) { var k = 0; ys.forEach(function (y, i) { if (y > ys[k]) { k = i; } }); return k; }
  function m3dvEdge(sum, z) { return mmInt(z - sum.strip_view.strip_start_m); }
  // the rise of the roll's surface that the colour shows: over the same roll with every nozzle
  // working, or (no stripe) over the coolant
  function m3dvRise(d) {
    var ref = d.against === 'healthy' ? d.healthy_surface_temperature_k : d.surface_temperature_k.map(function () { return d.coolant_temperature_k; });
    return d.surface_temperature_k.map(function (t, i) { return t - ref[i]; });
  }
  function m3dvWeak(sum) { return (sum.strip_view.nozzles || []).filter(function (n) { return n.state !== 'healthy'; }); }
  // the height of the drawing for 10 I-units (metres), a round number
  function m3dvPer10(most) {
    var x = M3DV_HIGH * 1000 / (most / 10), p = Math.pow(10, Math.floor(Math.log10(x))), k = [5, 4, 3, 2, 1].filter(function (v) { return v * p <= x * (1 + 1e-9); })[0];
    return k * p / 1000;
  }
  function m3dvScaleWords(per10, kind) {
    var n = 10, mm = per10 * 1000;
    while (mm < 5) { n *= 10; mm *= 10; }
    return n + ' I-units drawn ' + sig(mm, 3) + ' mm ' + kind;
  }
  // the estimate drawn on a set-up pass: the one with the larger shape; both sides of the strip
  function m3dvWaves(d) {
    var es = d.estimates.map(function (e) {
      var pts = e.x_m.map(function (x, i) { return [x, e.i_units[i]]; });
      if (e.half) { pts = pts.slice().reverse().map(function (p) { return [-p[0], p[1]]; }).concat(pts); }
      return {name: e.name, out: e.edge_outside_model, x: pts.map(function (p) { return p[0]; }), i: pts.map(function (p) { return p[1]; }), most: Math.max.apply(null, e.i_units), least: Math.min.apply(null, e.i_units)};
    });
    es.sort(function (a, b) { return b.most - a.most; });
    var e = es[0], k = m3dvTop(e.i), mid = (e.x[0] + e.x[e.x.length - 1]) / 2, half = (e.x[e.x.length - 1] - e.x[0]) / 2, at = Math.abs(e.x[k] - mid) / half, n = e.i.length;
    var both = Math.min(e.i[0], e.i[n - 1]) > 0;
    return {est: es, name: at > 0.8 ? (both ? 'Loose edges' : 'One loose edge') : at < 0.35 ? 'Loose centre' : 'Loose between the edge and the centre', per10: m3dvPer10(e.most)};
  }
  function m3dvDrawnMarks(d) {
    var P = V3.path ? V3.path.slice(V3.pathGap) : null, len = P ? m3dLengths(P).total : 2.5;
    if (d.pitch_m * 2.5 > len) { return {every: 1, gap: len / 2.5, scale: d.pitch_m / (len / 2.5)}; }
    var n = Math.max(1, Math.ceil(0.09 / d.pitch_m - 1e-9)); return {every: n, gap: n * d.pitch_m, scale: 1};
  }
  function m3dvNth(n) { return n + (n % 10 === 1 && n % 100 !== 11 ? 'st' : n % 10 === 2 && n % 100 !== 12 ? 'nd' : n % 10 === 3 && n % 100 !== 13 ? 'rd' : 'th'); }
  function m3dvMarksScale(d) {
    var w = m3dvDrawnMarks(d);
    return w.scale > 1 ? 'not to scale: drawn ' + sig(w.scale, 2) + ' times too close' : 'to scale along the strip' + (w.every > 1 ? ', every ' + m3dvNth(w.every) + ' ' + (d.shape === 'holes' ? 'hole' : 'mark') + ' drawn' : '');
  }
  function m3dvPitch(m) { return m < 1 ? sig(m * 1000, 3) + ' mm' : sig(m, 3) + ' m'; }
  function m3dvHz(d) {
    var f = d.frequencies_hz; if (!f.length) { return null; }
    var a = sig(Math.min.apply(null, f), 3), b = sig(Math.max.apply(null, f), 3);
    return {text: (a === b ? a : a + ' to ' + b) + ' Hz', slower: String(Math.max(1, Math.round(Math.max.apply(null, f) / M3DV_HZ / 10)) * 10)};
  }
  var M3DV_WORDS = {
    heat: function (sum, d) {
      var r = m3dvRise(d), k = m3dvTop(r), weak = m3dvWeak(sum), dev = sum.strip_view.thermal_profile.local_deviation_m, g = Math.max.apply(null, dev), hl = d.against === 'healthy';
      return '<p>The colour on the work rolls is how much hotter their surface is than ' + (hl ? 'with every nozzle working' : 'the coolant') + '.</p>' + m3dvList([
        ['Scale', 'colour, 0 to ' + sig(r[k], 3) + ' K'], ['Hottest at', m3dvEdge(sum, d.z_m[k]) + ' from the strip edge nearest nozzle 1'], hl && g > 0 ? ['Roll radius there', '+' + sig(g * 1e6, 3) + ' µm'] : null,
        isNum(d.max_rise_k) && hl ? ['Over the coolant', 'at most ' + sig(d.max_rise_k, 3) + ' K'] : null,
        weak.length ? ['Weak nozzles', weak.map(function (n) { return n.number + ' at ' + Math.round(n.level * 100) + ' %'; }).join(', ')] : null]);
    },
    flat: function (sum, d) {
      var a = m3dvTop(d.i_units), least = Math.min.apply(null, d.i_units), b = d.i_units.indexOf(least), most = Math.max.apply(null, d.i_units.map(Math.abs));
      return '<p>The exit strip is drawn higher where the model has it loose, lower where it has it tight.' + (V3.bandAt && V3.bandAt.length ? ' Two dark lines enclose each band you saw.' : '') + '</p>' + m3dvList([
        ['Scale', m3dvScaleWords(m3dvPer10(most), 'high')], ['Loosest', m3dvSigned(d.i_units[a]) + ' I-units at ' + m3dvEdge(sum, d.z_m[a])],
        ['Tightest', m3dvSigned(least) + ' I-units at ' + m3dvEdge(sum, d.z_m[b])]]) + '<p class="small">Places are from the strip edge nearest nozzle 1.</p>';
    },
    marks: function (sum, d) {
      return '<p>' + (d.shape === 'holes' ? 'Holes' : d.shape === 'none' ? 'Lines' : 'Marks') + ' repeat along the exit strip' + (d.range_words ? ', drawn at the spacing you entered. It fits only in part: ' : ' at the spacing that fits ') + '<strong>' + esc(d.cause_name) + '</strong>' + (d.source_plain ? ': <span data-m3dv-plain="1">' + esc(d.source_plain) + '</span>' : '') + '.</p>' +
        (d.source ? '<p class="small soft" data-m3dv-engine="1">' + esc(m3dWords().engine_name) + ': ' + esc(d.source) + '</p>' : '') + (d.shape === 'holes' ? '<p class="small">Drawn in the middle of the strip: their place across the width is not asked.</p>' : d.shape === 'none' ? '<p class="small">Each line stands for one repeat; the fault itself is not drawn.</p>' : '') + m3dvList([
        ['Scale', m3dvMarksScale(d)], d.range_words ? ['Model range', '<span data-m3dv-range="1">' + esc(d.range_words) + '</span>'] : ['Model spacing', m3dvPitch(d.pitch_m)], ['You entered', m3dvPitch(d.observed_pitch_m) + (isNum(d.observed_at_exit_speed_m_s) ? ' at ' + sig(d.observed_at_exit_speed_m_s, 3) + ' m/s' : '')],
        d.marks_per_turn ? ['Marks per turn', sig(d.marks_per_turn, 3)] : null]) + (d.range_words ? '<p class="small">The range goes from no slip to the most forward slip expected at this thickness.</p>' : '');
    },
    waves: function (sum, d) {
      var w = m3dvWaves(d), e = w.est[0], o = w.est[1], r = d.row_i_units;
      return '<p><strong data-m3dv-name="1">' + w.name + '</strong> on this pass: the exit strip is drawn with waves where the model has it loose.</p>' + m3dvList([
        ['Scale', m3dvScaleWords(w.per10, 'high')], ['Loosest', m3dvSigned(e.most) + ' I-units'], ['Tightest', m3dvSigned(e.least) + ' I-units']]) +
        (o ? '<p class="small">Drawn: the estimate ' + esc(e.name) + '. The other, ' + esc(o.name) + ', has ' + m3dvSigned(o.most) + ' at its loosest.</p>' : '') + '<p class="small">' + esc(m3dWords().waves_scale) + (r ? ' The row Flatness of the check (' + sig(r[0], 3) + ' to ' + sig(r[1], 3) + ' I-units) leaves out the outermost strip.' : '') +
        (e.out ? ' At the edge the strip would be slack there, which the roll model cannot describe: read it as very loose.' : '') + '</p>';
    },
    chatter: function (sum, d) {
      var hz = m3dvHz(d), still = m3dReduce();
      return '<p>' + (d.kind === 'outside' || m3dvAbove(d) ? 'This pass runs faster than the speed at which chatter starts in the model.' : d.kind === 'close' || d.kind === 'state' ? 'This pass runs close to the speed at which chatter starts in the model.' : 'Whether this pass runs faster than the speed at which chatter starts depends on the estimate.') +
        (still ? ' The stand is outlined; it does not move, as your computer asks for less motion.' : ' The upper and the lower rolls are drawn moving apart and together.') + '</p>' + m3dvList([
        ['Speed', esc(d.value)], ['Chatter limit', esc(d.limit)], d.margin ? ['Margin', esc(d.margin)] : null, hz ? ['Frequency', hz.text] : null,
        hz && !still ? ['Drawn', 'about ' + hz.slower + ' times slower'] : null]) + '<p class="small">' + esc(m3dWords().chatter_scale) + '</p>';
    }
  };

  // ------------------------------------------------------------------ colours and shapes
  // chatter as the row states it ("above it by ..."), where the row is not judged
  function m3dvAbove(d) { return d.kind === 'state' && /^above/.test(d.margin || ''); }
  // the colour of a value: loose (or hot) one way, tight the other, the strip's own colour at 0
  function m3dvInk(most) {
    var T = window.THREE, mid = new T.Color(m3dTok('--m3-mid')), up = new T.Color(m3dTok('--m3-loose')), down = new T.Color(m3dTok('--m3-tight'));
    return function (v) { var u = Math.max(-1, Math.min(1, v / most)); return mid.clone().lerp(u < 0 ? down : up, Math.pow(Math.abs(u), 0.8)); };
  }
  function m3dvAt(xs, ys) {
    return function (x) {
      var n = xs.length, k = 0; if (x <= xs[0]) { return ys[0]; } if (x >= xs[n - 1]) { return ys[n - 1]; }
      while (xs[k + 1] < x) { k += 1; }
      return ys[k] + (ys[k + 1] - ys[k]) * (x - xs[k]) / (xs[k + 1] - xs[k]);
    };
  }
  function m3dvPaint3(g, cols) {
    var pos = g.attributes.position, a = new Float32Array(cols.length * 3);
    cols.forEach(function (c, i) { a[3 * i] = c.r; a[3 * i + 1] = c.g; a[3 * i + 2] = c.b; });
    g.setAttribute('color', new pos.constructor(a, 3));
    return g;
  }
  // the exit strip from the gap to the exit roll as a sheet lifted by high(z, s, S) metres (s: the
  // way from the gap, S: to the exit roll), one point every step along it
  function m3dvSheet(zs, step, high, ink) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap, V3.pathExit + 1), L = m3dLengths(P), n = Math.max(2, Math.round(L.total / step) + 1), m = zs.length;
    var g = new T.PlaneGeometry(1, 1, n - 1, m - 1), pos = g.attributes.position, cols = [];
    for (var i = 0; i < n; i++) {
      var s = L.total * i / (n - 1), j = 0, r = s; while (j < L.seg.length - 1 && r > L.seg[j]) { r -= L.seg[j]; j += 1; }
      var a = P[j], b = P[j + 1], f = Math.min(1, r / L.seg[j]), nx = -(b[1] - a[1]) / L.seg[j], ny = (b[0] - a[0]) / L.seg[j];
      for (var k = 0; k < m; k++) {
        var h = V3.stripT + high(zs[k], s, L.total);
        pos.setXYZ(k * n + i, a[0] + (b[0] - a[0]) * f + nx * h, a[1] + (b[1] - a[1]) * f + ny * h, zs[k]);
        if (ink) { cols[k * n + i] = ink(zs[k]); }
      }
    }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return ink ? m3dvPaint3(g, cols) : g;
  }
  function m3dvEase(x) { var u = Math.max(0, Math.min(1, x)); return u * u * (3 - 2 * u); }
  function m3dvEnds(s, S) { return m3dvEase(s / 0.3) * m3dvEase((S - s) / 0.25); }       // flat at the gap and at the exit roll
  function m3dvAcross(zs) {
    var d = V3.dims, a = d.zo - d.W / 2, out = []; for (var i = 0; i <= 64; i++) { out.push(a + d.W * i / 64); }
    return out.concat((zs || []).filter(function (z) { return z > a && z < a + d.W; })).sort(function (x, y) { return x - y; });
  }
  function m3dvMesh(ov, g, m, place) { var o = new window.THREE.Mesh(g, m); if (place) { o.userData.place = place; } else { o.userData.noPick = true; } ov.group.add(o); return o; }
  // the exit strip is cut where the sheet replaces it
  function m3dvCut(on) {
    var cut = on ? V3.pathExit - V3.pathGap : 0, d = V3.dims, s = V3.strips[1];
    if (V3.stripCut === cut) { return; }
    V3.stripCut = cut; s.geometry.dispose();
    s.geometry = m3dRibbon(V3.path.slice(V3.pathGap + cut), d.zo - d.W / 2, d.zo + d.W / 2, V3.stripT);
  }
  function m3dvKeyBar(ink, lo, hi, a, b) {
    var st = []; for (var i = 0; i <= 12; i++) { st.push('#' + ink(lo + (hi - lo) * i / 12).getHexString()); }
    return '<span class="m3dv-bar" style="background:linear-gradient(90deg,' + st.join(',') + ')"></span><span class="m3dv-ends"><span>' + a + '</span><span>' + b + '</span></span>';
  }
  var M3DV_BUILD = {
    heat: function (ov, sum, d) {
      var T = window.THREE, r = m3dvRise(d), most = Math.max.apply(null, r), ink = m3dvInk(most), at = m3dvAt(d.z_m, r), D = V3.dims, N = 72, R = 56;
      var g = new T.CylinderGeometry(1, 1, 1, R, N, true), pos = g.attributes.position, cols = [];
      for (var i = 0; i < pos.count; i++) { cols.push(ink(at((pos.getY(i) + 0.5) * D.L))); }        // the axis of a roll points along +z
      m3dvPaint3(g, cols);
      var m = new T.MeshBasicMaterial({vertexColors: true});
      V3.parts.work_rolls.slice(0, 2).forEach(function (o) { var s = m3dvMesh(ov, g, m, 'work_rolls'); s.rotation.x = Math.PI / 2; s.scale.set(D.rw * 1.012, D.L * 0.998, D.rw * 1.012); s.position.copy(o.position); });
      var k = m3dvTop(r), top = V3.parts.work_rolls[0].position;
      m3dvWeak(sum).slice(0, 4).forEach(function (n) { ov.tags.push({p: new T.Vector3(V3.anchors.sprays.x, V3.anchors.sprays.y, n.position_m - D.L / 2), text: 'Nozzle ' + n.number + ': ' + Math.round(n.level * 100) + ' %', dy: -34}); });
      if (d.against === 'healthy') { ov.tags.push({p: new T.Vector3(-D.rw * 0.5, top.y + D.rw * 0.88, d.z_m[k] - D.L / 2), text: '+' + sig(most, 3) + ' K', dy: -34}); }
      // the backup rolls would hide the work rolls: drawn see-through while this is shown
      V3.mats.forEach(function (x) { if (x.place === 'backup_rolls') { ov.faded.push(x.mat); x.mat.transparent = true; x.mat.opacity = 0.16; x.mat.depthWrite = false; x.mat.needsUpdate = true; } });
      ov.data = {max: most, at: d.z_m[k]};
      ov.key = m3dvKeyBar(ink, 0, most, '0', sig(most, 3) + ' K') + '<span>hotter than ' + (d.against === 'healthy' ? 'with every nozzle working' : 'the coolant') + '</span>';
    },
    flat: function (ov, sum, d) {
      var T = window.THREE, most = Math.max.apply(null, d.i_units.map(Math.abs)), hi = Math.max.apply(null, d.i_units), lo = Math.min.apply(null, d.i_units), per = m3dvPer10(most) / 10, ink = m3dvInk(most), at = m3dvAt(d.z_m, d.i_units), L = V3.dims.L;
      function high(z, s, S) { return per * at(z + L / 2) * m3dvEnds(s, S); }
      m3dvCut(true);
      m3dvMesh(ov, m3dvSheet(m3dvAcross([d.z_m[m3dvTop(d.i_units)] - L / 2]), 0.09, high, function (z) { return ink(at(z + L / 2)); }), new T.MeshStandardMaterial({vertexColors: true, roughness: 0.9, side: T.DoubleSide}), 'strip');
      var dark = new T.MeshBasicMaterial({color: m3dPal().band, side: T.DoubleSide});
      V3.bandAt.forEach(function (b) { [-1, 1].forEach(function (s) { var z = b.z + s * b.w / 2; m3dvMesh(ov, m3dvSheet([z - 0.006, z + 0.006], 0.09, function (q, u, S) { return high(z, u, S) + 0.006; }), dark, 'strip'); }); });
      ov.sheet = true; ov.data = {max: hi, min: lo, at: d.z_m[m3dvTop(d.i_units)], per10: per * 10};
      ov.key = m3dvKeyBar(ink, Math.min(lo, 0), Math.max(hi, 0), lo < 0 ? 'tight ' + m3dvSigned(lo) : '0', 'loose ' + m3dvSigned(hi)) + '<span>' + m3dvScaleWords(per * 10, 'high') + '</span>';
    },
    waves: function (ov, sum, d) {
      var T = window.THREE, w = m3dvWaves(d), e = w.est[0], per = w.per10 / 10, most = Math.max(e.most, -e.least), ink = m3dvInk(most), D = V3.dims, off = e.x[0] + e.x[e.x.length - 1] === 0 ? D.zo : 0, at = m3dvAt(e.x, e.i);
      var S1 = 0; V3.path.slice(V3.pathGap, V3.pathExit + 1).forEach(function (p, i, P) { if (i && p[0] <= D.xS) { S1 += Math.hypot(p[0] - P[i - 1][0], p[1] - P[i - 1][1]); } });
      // waves where the strip is loose, as high from top to bottom as the scale says; none on the flatness roll
      function high(z, s, S) { return per * Math.max(0, at(z - off)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * s / M3DV_WAVE)) * m3dvEnds(s, S) * m3dvEase((Math.abs(s - S1) - 0.05) / 0.12); }
      m3dvCut(true);
      m3dvMesh(ov, m3dvSheet(m3dvAcross(), 0.03, high, function (z) { return ink(at(z - off)); }), new T.MeshStandardMaterial({vertexColors: true, roughness: 0.75, side: T.DoubleSide}), 'strip');
      ov.sheet = true; ov.data = {max: e.most, min: e.least, per10: w.per10, name: w.name};
      ov.key = '<b>' + w.name + '</b>' + m3dvKeyBar(ink, Math.min(e.least, 0), e.most, e.least < 0 ? 'tight ' + m3dvSigned(e.least) : '0', 'loose ' + m3dvSigned(e.most)) + '<span>' + m3dvScaleWords(w.per10, 'high') + '</span>';
    },
    marks: function (ov, sum, d) {
      var T = window.THREE, D = V3.dims, w = m3dvDrawnMarks(d), P = V3.path.slice(V3.pathGap), len = m3dLengths(P), n = Math.max(1, Math.floor(len.total / w.gap)), ink = m3dPal().band;
      var mesh = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshBasicMaterial({color: ink}), n);
      mesh.userData.place = 'strip'; mesh.frustumCulled = false; ov.group.add(mesh);
      ov.dot = d.shape === 'holes' || d.shape === 'scratches' || d.shape === 'dots';
      ov.marks = {dot: ov.dot, mesh: mesh, n: n, gap: w.gap, P: P, len: len, t: 0};
      // a roll's own marks: that many round it, turning with it
      var k = d.marks_per_turn, rolls = d.place === 'work_rolls' || d.place === 'backup_rolls' ? V3.parts[d.place].slice(0, 2) : [];
      if (rolls.length && k === Math.round(k) && k <= 240) {
        var R = d.place === 'work_rolls' ? [D.rw, D.rw] : [D.rb, D.rb2], len2 = d.place === 'work_rolls' ? D.L : D.Lb;
        rolls.forEach(function (o, j) {
          var im = new T.InstancedMesh(mesh.geometry, mesh.material, k), mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler();
          for (var i = 0; i < k; i++) { var a = 2 * Math.PI * i / k; e.set(0, 0, a); q.setFromEuler(e); mx.compose(new T.Vector3(R[j] * Math.cos(a), R[j] * Math.sin(a), 0), q, new T.Vector3(0.008, Math.min(ov.dot ? 0.05 : 0.014, 2 * Math.PI * R[j] / k / 3), ov.dot ? 0.05 : len2 * 0.99)); im.setMatrixAt(i, mx); }
          im.userData.place = d.place; o.add(im); ov.extra.push(im);
        });
        ov.data = {round: k};
      }
      ov.place = d.place; ov.name = d.cause_name;
      ov.data = Object.assign(ov.data || {}, {pitch: d.pitch_m, gap: w.gap, every: w.every, place: d.place}, d.range_words ? {range: d.range_words} : {});
      ov.key = '<b>' + m3dvPitch(d.pitch_m) + ' between ' + (d.shape === 'holes' ? 'holes' : d.shape === 'none' ? 'lines' : 'marks') + (d.range_words ? ', as you entered' : '') + '</b><span>' + (d.range_words ? 'the model gives ' + esc(d.range_words) + '; ' : '') + m3dvMarksScale(d) + '</span>';
      m3dvMarks(ov.marks, 0);
    },
    chatter: function (ov, sum, d) {
      var T = window.THREE, hz = m3dvHz(d), still = m3dReduce();
      if (still) {
        var b = {x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9, z0: 1e9, z1: -1e9}, m = new T.MeshBasicMaterial({color: m3dPal().status[d.kind]}), t = 0.045;
        V3.corners.stand.forEach(function (cs) { cs.forEach(function (c) { ['x', 'y', 'z'].forEach(function (a) { b[a + 0] = Math.min(b[a + 0], c[a] - 0.04); b[a + 1] = Math.max(b[a + 1], c[a] + 0.04); }); }); });
        var im = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), m, 12), mx = new T.Matrix4(), q = new T.Quaternion(), i = 0, X = [b.x0, b.x1], Y = [b.y0, b.y1], Z = [b.z0, b.z1];
        function put(x, y, z, sx, sy, sz) { im.setMatrixAt(i, mx.compose(new T.Vector3(x, y, z), q, new T.Vector3(sx + t, sy + t, sz + t))); i += 1; }
        Y.forEach(function (y) { Z.forEach(function (z) { put((b.x0 + b.x1) / 2, y, z, b.x1 - b.x0, 0, 0); }); X.forEach(function (x) { put(x, y, (b.z0 + b.z1) / 2, 0, 0, b.z1 - b.z0); }); });
        X.forEach(function (x) { Z.forEach(function (z) { put(x, (b.y0 + b.y1) / 2, z, 0, b.y1 - b.y0, 0); }); });
        im.userData.noPick = true; ov.group.add(im);
      } else { ov.shake = V3.halves.map(function (h) { return {obj: h.obj, y: h.obj.position.y, s: h.s}; }); }
      ov.data = {hz: d.frequencies_hz.join(' '), drawnhz: still ? 0 : M3DV_HZ, still: still ? 'yes' : 'no'};
      ov.key = '<b>' + esc(d.kind === 'state' ? (m3dvAbove(d) ? 'Above' : 'Close to') + ' the model\'s onset speed' : cap(M.mill_places.row_kinds.filter(function (k) { return k.id === d.kind; })[0].label)) + '</b><span>' + esc(d.value) + ', limit ' + esc(d.limit) + '</span><span>' + (still ? 'the stand is outlined' : 'drawn ' + (hz ? 'about ' + hz.slower + ' times slower' : 'slowed down') + ' and much larger') + '</span>';
    }
  };

  // ------------------------------------------------------------------ on the model
  // called whenever what the model shows is set (m3dShow): the overlay asked for is built when it,
  // the pass or the model changed, the one before it taken off
  function m3dvApply(slot) {
    var sum = m3dInput(V3.mode) ? null : S.summary, on = sum && V3.root ? m3dvOn(sum) : '', kind = on === 'flat' && V3.mode === 'setup' ? 'waves' : on;
    var key = on ? [kind, S.run && S.run.id, V3.mode === 'setup' ? m3dsPass().label : '', V3.key, V3.bandKey, m3dReduce(), m3dTok('--m3-loose'), on === 'values' ? V3.val + (V3.val === 'coil_pressure' ? V3.coils.rewind.R.toFixed(3) : '') : ''].join('|') : '';
    if (V3.ovKey !== key) {
      m3dvOff();
      if (on) {
        var ov = {id: on, kind: kind, group: new window.THREE.Group(), tags: [], extra: [], faded: [], key: '', data: null};
        V3.ov = ov; V3.root.add(ov.group);
        M3DV_BUILD[kind](ov, sum, m3dvData(sum, on));
      }
      V3.ovKey = key;
    }
    var o = V3.ov, k = slot.querySelector('.m3d-key');
    if (o && o.place) { V3.hi = o.place; V3.name = o.name; }
    if (o && o.vals && V3.mode !== 'setup') { V3.hi = null; V3.name = ''; V3.nozHi = {}; }      // orange is the value selected
    if (o && o.kind === 'heat') { m3dvWeak(sum).forEach(function (n) { V3.nozHi[n.index] = true; }); }
    if (V3.bands) { V3.bands.children.forEach(function (b) { if (b.userData.flat) { b.visible = !(o && o.sheet); } }); }
    if (V3.seen) { V3.seen.visible = !(o && o.marks); }
    V3.ticks.mesh.visible = !V3.seen && !(o && (o.sheet || o.marks));
    Object.keys(slot.dataset).forEach(function (n) { if (/^m3dv/.test(n)) { delete slot.dataset[n]; } });
    slot.setAttribute('data-m3dv-on', on);
    if (o) { Object.keys(o.data).forEach(function (n) { slot.setAttribute('data-m3dv-' + n, String(o.data[n])); }); slot.setAttribute('data-m3dv-shake', o.shake ? 'yes' : 'no'); }
    if (k) { k.hidden = !o || !o.key; if (o && o.key && k.m3dvKey !== o.key) { k.m3dvKey = o.key; k.innerHTML = '<span class="m3dv-t">' + esc(m3dvName(sum, on)) + '</span>' + o.key; } }
    m3dvLoop();
  }
  function m3dvOff() {
    var o = V3.ov; V3.ov = null; V3.ovKey = '';
    if (!o) { return; }
    if (o.shake) { o.shake.forEach(function (h) { h.obj.position.y = h.y; }); }
    o.faded.forEach(function (m) { m.transparent = false; m.opacity = 1; m.depthWrite = true; m.needsUpdate = true; });
    o.extra.forEach(function (x) { x.parent.remove(x); x.dispose(); });
    V3.root.remove(o.group); m3dFree(o.group);
    if (o.sheet) { m3dvCut(false); }
  }
  // the marks carried on with the strip
  function m3dvMarks(k, adv) {
    var T = window.THREE, mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), size = k.dot ? new T.Vector3(0.05, 0.005, 0.05) : new T.Vector3(0.016, 0.005, V3.dims.W * 0.96), p = new T.Vector3();
    k.t = (k.t + adv) % k.gap;
    for (var i = 0; i < k.n; i++) {
      var s = i * k.gap + k.t, j = 0; while (j < k.len.seg.length - 1 && s > k.len.seg[j]) { s -= k.len.seg[j]; j += 1; }
      var a = k.P[j], b = k.P[j + 1], f = Math.min(1, s / k.len.seg[j]), t = Math.atan2(b[1] - a[1], b[0] - a[0]);
      e.set(0, 0, t); q.setFromEuler(e);
      p.set(a[0] + (b[0] - a[0]) * f - Math.sin(t) * 0.008, a[1] + (b[1] - a[1]) * f + Math.cos(t) * 0.008, V3.dims.zo);
      mx.compose(p, q, size); k.mesh.setMatrixAt(i, mx);
    }
    k.mesh.instanceMatrix.needsUpdate = true;
  }
  function m3dvMove(adv) { if (V3.ov && V3.ov.marks) { m3dvMarks(V3.ov.marks, adv); } }
  // the shake of the roll stack: its own slow clock, apart from the coil played; never under
  // reduced motion, nor out of sight
  function m3dvLoop() {
    if (V3.shakeRaf || !V3.ov || !V3.ov.shake) { return; }
    var step = function (now) {
      V3.shakeRaf = 0;
      var o = V3.ov;
      if (!o || !o.shake || !V3.r || !V3.canvas.parentNode || !V3.visible || document.hidden) { return; }
      var a = M3DV_SHAKE * (0.5 - 0.5 * Math.cos(2 * Math.PI * M3DV_HZ * now / 1000));
      o.shake.forEach(function (h) { h.obj.position.y = h.y + h.s * a; });
      if (V3.slot) { V3.slot.setAttribute('data-m3dv-open', a.toFixed(4)); }
      if (!V3.move) { m3dDraw(); }
      V3.shakeRaf = requestAnimationFrame(step);
    };
    V3.shakeRaf = requestAnimationFrame(step);
  }
  document.addEventListener('visibilitychange', function () { if (V3.on && !document.hidden) { m3dvLoop(); } });
  // the labels of an overlay: [{x, y, text, r}] in the picture
  function m3dvTags() {
    return (V3.ov ? V3.ov.tags : V3.tags).map(function (t) { var q = m3dProj(t.p); return {x: q.x, y: q.y, z: q.z, text: t.text, dy: t.dy}; })
      .filter(function (q) { return q.z < 1 && q.x > 0 && q.x < V3.sizeW && q.y > 0 && q.y < V3.sizeH; });
  }

  // ------------------------------------------------------------------ choosing
  // the card of a cause result, after what is drawn changed (the button with the focus keeps it)
  function m3dvCausePaint(sum) {
    var side = V3.slot.querySelector('#m3d-side'), act = document.activeElement, val = act && side.contains(act) && act.getAttribute('data-m3dval');
    V3.slot.querySelector('[data-m3dv-part="bar"]').innerHTML = m3dvBar(sum); side.innerHTML = m3dSideResult(sum);
    m3dShow(V3.slot, m3dShowCause(sum)); m3dColours(); m3dDraw(); m3dPin();
    var b = val && side.querySelector('[data-m3dval="' + val + '"]'); if (b) { b.focus({preventScroll: true}); }
  }
  function m3dvPick(id) {
    var sum = S.summary, d = id ? m3dvData(sum, id) : {available: true}, was = m3dvOn(sum);
    m3dvalStop(); if (id !== V3.show) { V3.val = ''; }
    // a result by published rules has a few values only and none is drawn by itself: the first is selected
    if (id === 'values' && sum.fault_kind && d.available && V3.show !== id) { V3.val = d.values[0].id; }
    if (d.available) { V3.show = id; V3.why = ''; } else { V3.why = V3.why === id ? '' : id; }
    if (V3.mode === 'setup') { if (!V3.playing) { V3.side = 'pass'; V3.sel = null; } m3dsPaint(); }
    else {
      m3dvCausePaint(sum); V3.slot.querySelector('#m3d-side').scrollTop = 0;
    }
    var b = V3.slot.querySelector('[data-m3dv="' + id + '"]'), on = m3dvOn(sum);
    if (b) { b.focus({preventScroll: true}); }
    // the view that shows it best, unless the person has turned the model
    if (on !== was && !V3.touched) { m3dView(on === 'values' && V3.val ? m3dvalView(V3.val) : on ? M3DV_GO[on] : 'whole', true); m3dDraw(); }
    announce(d.available ? (id ? m3dvName(sum, id) + ' drawn on the mill.' : 'Nothing drawn on the mill.') : d.reason);
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3dv]');
    if (t && V3.on && V3.r && V3.slot && V3.slot.contains(t)) { m3dvPick(t.getAttribute('data-m3dv')); }
  });
  // ------------------------------------------------------------------ the 3D view: steps 1 and 2, holes and edge faults (issue 97, package 4)
  // Steps 1 "What do you see?" and 2 "What are you rolling?" have the model above the questions
  // (beside them from 1600 px), small and foldable, drawn from the answers as they stand: what was
  // seen on the exit strip (bands at their places, marks at their spacing, holes, edges), the width
  // and the coils to scale, the pass as small labels. The question with the focus or the pointer lights
  // its places (band_plain.MILL_STEP_QUESTION_PLACES). Nothing here is computed by a model, and the
  // panel says so. The result of a fault kind without a model (band_faults) has the card "On the mill"
  // too: its causes, their places and how the kind is drawn are the tables MILL_FAULT_CAUSE_PLACES
  // and MILL_FAULT_KINDS, so that a kind added there needs nothing here. Uses V3 and 06k_mill3d.js.
  function m3dqSlot(step) {
    if (!V3.on || !M.mill_places) { return ''; }
    var w = m3dWords();
    return '<div class="m3dcols m3dq-cols"><div class="m3d m3dq' + (V3.shut ? ' shut' : '') + '" data-m3d="' + step + '" data-m3d-state="loading" role="group" aria-label="The mill in 3D with what you entered">' +
      '<div class="m3dq-head"><h3>' + esc(w.card) + '</h3><div class="m3d-places" role="group" aria-label="Places on the mill"></div><button type="button" class="btn link" data-m3dq-fold="1" aria-expanded="' + (V3.shut ? 'false' : 'true') + '">' + esc(V3.shut ? w.open : w.hide) + '</button></div>' +
      '<div class="m3dq-body"><div class="m3d-grid">' + m3dStage(null) + '<div class="m3d-side" id="m3d-side">' + m3dqSide(step) + '</div></div>' + m3dHonest() + '</div></div><div class="m3dform">';
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3dq-fold]');
    if (!t || !V3.on) { return; }
    V3.shut = !V3.shut;
    t.textContent = V3.shut ? m3dWords().open : m3dWords().hide; t.setAttribute('aria-expanded', V3.shut ? 'false' : 'true');
    t.closest('.m3dq').classList.toggle('shut', V3.shut);
    schedulePersist(); m3dMount();
  });

  // ------------------------------------------------------------------ what was entered
  function m3dqGiven(q) { return !!q && (q.id === 'orientation' || obsVisible(q)); }       // asked for this kind of fault and of marks
  function m3dqVal(id) { return m3dqGiven(Q[id]) ? val(id) : null; }
  // the spacing entered: of several speeds the one nearest the speed of the pass, as the result takes it
  function m3dqPitch(list, speed) {
    var rows = (Array.isArray(list) ? list : []).filter(function (r) { return r && isNum(r.pitch_m) && r.pitch_m > 0; });
    rows = sortBy(rows, function (r) { return isNum(speed) && isNum(r.exit_speed_m_s) ? Math.abs(r.exit_speed_m_s - speed) : 0; }, false);
    return rows.length ? {pitch_m: rows[0].pitch_m / 1000, speed: rows[0].exit_speed_m_s, n: rows.length} : null;
  }
  function m3dqBandsMm() { var W = val('strip_width'), v = m3dqVal('band_positions'); return (Array.isArray(v) ? v : []).filter(function (x) { return isNum(x) && x >= 0 && (!isNum(W) || x <= W); }); }
  // how a fault kind is drawn: {draw, legend, note, edges, shape}, the kind's own way or, for an
  // answer that changes it altogether (a pattern on the coil end is no dark edge), that answer's
  function m3dqKind(k, get) {
    var f = M.mill_places.fault_kinds[k], a = f && f.answers && f.answers[1][get(f.answers[0])];
    return a ? {draw: a.draw, legend: a.legend, note: a.note, edges: null, shape: null} : f || null;
  }
  // what is drawn of a fault kind: {kind, pitch_m, sides, shape}; get: the answers it is read from
  function m3dqFault(k, get, pitch) {
    var f = m3dqKind(k, get);
    if (!f || f.draw === 'none') { return null; }
    return {kind: f.draw, pitch_m: f.draw === 'holes' && pitch ? pitch.pitch_m : null, sides: f.edges ? get(f.edges) || null : null,
      shape: f.shape ? f.shape[1][get(f.shape[0])] || null : null};
  }
  function m3dqWhat() {
    var fk = faultKind(), p = m3dqPitch(m3dqVal('pitch_observations'), val('exit_speed'));
    if (isSetup()) { return null; }
    if (fk !== 'bands') { return m3dqFault(fk, m3dqVal, p); }
    var o = val('orientation');
    if (!o || (o === 'longitudinal' && m3dqBandsMm().length)) { return null; }
    return {kind: {longitudinal: 'along', transverse: 'across'}[o] || o, pitch_m: o !== 'longitudinal' && p ? p.pitch_m : null, faces: o !== 'longitudinal' ? m3dqVal('faces') : null};
  }
  function m3dqReduction() { var a = val('entry_gauge'), b = val('exit_gauge'); return isNum(a) && isNum(b) && a > b && b > 0 ? (1 - b / a) * 100 : null; }
  // the pass as small labels: the unwind, the gap, the rewind
  function m3dqTags() {
    var T = window.THREE, d = V3.dims, a = val('entry_tension'), b = val('exit_tension'), v = val('exit_speed'), r = m3dqReduction(), out = [];
    var c = V3.circles, z = d.zo, u = c[0], w = c[c.length - 1];
    if (isNum(a)) { out.push({p: new T.Vector3(u.x, u.y + u.r, z), text: 'Entry ' + sig(a, 3) + ' MPa', dy: -26}); }
    if (r !== null) { out.push({p: new T.Vector3(0, 0.02, z + d.W / 2), text: sig(r, 3) + ' % thinner', dy: 40}); }
    if (isNum(b) || isNum(v)) { out.push({p: new T.Vector3(w.x, w.y + w.r, z), text: 'Exit ' + [isNum(b) ? sig(b, 3) + ' MPa' : '', isNum(v) ? sig(v, 3) + ' m/min' : ''].filter(Boolean).join(', '), dy: -30}); }
    return out;
  }

  // ------------------------------------------------------------------ the panel
  function m3dqNum(id) { var v = val(id); return isNum(v) ? esc(v.toLocaleString('en-GB', {maximumSignificantDigits: 5}) + (Q[id].unit_label ? ' ' + Q[id].unit_label : '')) : null; }
  var M3DQ_DIR = {longitudinal: 'stripes along the strip', transverse: 'marks across the strip', diagonal: 'marks at an angle', chevron: 'V-shaped marks', irregular: 'irregular marks'};
  function m3dqSideSee() {
    var fk = faultKind(), o = val('orientation'), p = m3dqPitch(m3dqVal('pitch_observations'), val('exit_speed')), rows = [], note = [], w = m3dqWhat(), holes = !!w && w.kind === 'holes';
    if (fk !== 'bands') { rows.push(['You see', esc(FAULT_SHORT[fk] || fk)]); }
    else if (o) { rows.push(['You see', esc(M3DQ_DIR[o] || o)]); }
    else { return '<p class="small">Pick the direction of the marks: they are drawn on the strip after the roll gap.</p>'; }
    if (m3dqGiven(Q.band_positions) && o === 'longitudinal') {
      var b = m3dqBandsMm();
      rows.push(['Places', b.length ? esc(b.map(function (x) { return Math.round(x).toLocaleString('en-GB'); }).join(', ')) + ' mm from the strip edge nearest nozzle 1' : 'not entered']);
      note.push(b.length ? 'The bands are drawn wider than to scale.' : 'The three stripes only show the direction.');
    }
    if (m3dqGiven(Q.pitch_observations) && (fk !== 'bands' || o !== 'longitudinal')) {
      rows.push(['Spacing', p ? esc(m3dvPitch(p.pitch_m)) + (isNum(p.speed) ? ' at ' + esc(sig(p.speed, 3)) + ' m/min' : '') : 'not entered']);
      if (w && w.kind !== 'irregular' && (fk === 'bands' || holes)) { note.push(p ? 'Drawn ' + m3dvMarksScale({pitch_m: p.pitch_m, shape: w.kind}) + '.' : holes ? 'The holes are drawn anywhere.' : 'The spacing drawn means nothing yet.'); }
    }
    if (m3dqGiven(Q.faces) && o !== 'longitudinal' && val('faces')) {
      rows.push(['Faces', val('faces') === 'both' ? 'both' : 'one']);
      if (val('faces') === 'one') { note.push('Drawn on the upper face: which one is not asked.'); }
    }
    if (w && w.kind === 'edges') {
      note.push('The dark edges are drawn wider than to scale.');
      rows.push(['Edges', w.sides === 'one' ? 'one' : w.sides === 'both' ? 'both' : 'not entered']);
      if (w.sides === 'one') { note.push('Drawn on the near edge: which one is not asked.'); }
    }
    var own = fk !== 'bands' && m3dqKind(fk, m3dqVal);
    if (own && own.note) { note.push(own.note); }
    return m3dvList(rows) + (note.length ? '<p class="small">' + esc(note.join(' ')) + '</p>' : '');
  }
  function m3dqSideRolling() {
    var prod = val('product'), name = '', a = m3dqNum('entry_gauge'), b = m3dqNum('exit_gauge'), al = [val('alloy'), val('temper')].filter(Boolean).join(' '), i = V3.root ? V3.info : {};
    var gauges = isNum(val('entry_gauge')) && isNum(val('exit_gauge')) ? (a === b ? a : a + ' to ' + b) : a || b;
    function coil(x) { return esc(x.size.replace(/^coil /, '')); }
    M.products.forEach(function (g) { g.products.forEach(function (p) { if (p.id === prod) { name = p.name; } }); });
    return m3dvList([['Product', prod ? esc(name || prod) : 'not chosen'], al ? [val('alloy') ? 'Alloy' : 'Temper', esc(al)] : null, ['Width', m3dqNum('strip_width') || 'not entered'],
      ['Thickness', gauges ? gauges + ', too thin to draw' : 'not entered'],
      i.unwind ? ['Unwind', coil(i.unwind)] : null, i.rewind ? ['Rewind', coil(i.rewind)] : null]);
  }
  function m3dqSide(step) { return m3dqSideSel(step) + '<p class="small soft" data-m3dq-said="1">' + esc(m3dWords().entered) + '</p>' + (step === 'see' ? m3dqSideSee() : m3dqSideRolling()); }

  // the place chosen, on top of the panel: with the links to its questions when it was chosen in the view
  function m3dqSideSel(step) {
    var p = V3.mode === step && V3.sel ? m3dPlace(V3.sel) : null, es = V3.entries;
    if (!p) { return ''; }
    return '<div class="m3dq-sel"><h3>' + esc(p.label) + '</h3>' + (V3.from === 'form' ? (p.help ? '<p class="small">' + esc(p.help) + '</p>' : '') :
      es.length ? '<p class="small"><strong>Its questions</strong> in this step:</p><ul class="m3d-go">' + es.map(function (e, i) { return '<li><button type="button" class="btn link" data-m3d-go="' + i + '">' + esc(e.title) + '</button></li>'; }).join('') + '</ul>' :
        '<p class="small soft">No question of this place is shown in this step.</p>') + '</div>';
  }

  // ------------------------------------------------------------------ the question lights its place
  function m3dqPlaces(node) {
    var id = node && node.getAttribute('data-q'), mp = M.mill_places, det;
    if (node && node.classList.contains('picks')) { id = 'orientation'; }
    if (!id || !Q[id]) { return {id: id || '', at: []}; }
    det = node.closest('details[data-group]');
    // a question of step 3 asked in step 2 (what the product must meet): its own place, or its group's
    var at = mp.step_questions[id] || [mp.target_questions[id] || mp.questions[id] || (det && mp.groups[det.getAttribute('data-group')]) || mp.off.id];
    return {id: id, at: at.filter(function (p) { return p !== mp.off.id; })};
  }
  // the same with "Not on the mill" as a place of its own, for what is under a node of the form: a
  // question, or the title of a fold (the place most of its questions have)
  function m3dqOf(q) { var x = m3dqPlaces(q); return !x.id ? null : {id: x.id, at: x.at.length ? x.at : [M.mill_places.off.id]}; }
  function m3dqAt1(n) {
    var q = m3dqAsk(n), sum = !q && n.closest('summary'), p;
    if (q) { return m3dqOf(q); }
    p = sum && m3dMost(sum.parentNode, function (x) { var o = m3dqOf(x); return o ? o.at[0] : M.mill_places.off.id; });
    return p ? {id: '', at: [p]} : null;
  }
  // the questions of a place in the form as drawn now, from the top
  function m3dqEntries(place) {
    var out = [], seen = {};
    app.querySelectorAll('.m3dform .q[data-q],.m3dform .picks').forEach(function (n) {
      var o = m3dqOf(n); if (!o || seen[o.id] || o.at.indexOf(place) < 0) { return; }
      seen[o.id] = true; out.push({node: n, first: n, title: qWord(Q[o.id]), n: 1, key: false});
    });
    return out;
  }
  // the tags: only the places this step asks about
  function m3dqTagsHtml() {
    var mp = M.mill_places, have = {};
    app.querySelectorAll('.m3dform .q[data-q],.m3dform .picks').forEach(function (n) { var o = m3dqOf(n); if (o) { o.at.forEach(function (p) { have[p] = true; }); } });
    return mp.places.concat([mp.off]).filter(function (p) { return have[p.id]; }).map(function (p) {
      var on = V3.sel === p.id;
      return '<button type="button" class="m3d-pl' + (on ? ' on' : '') + '" data-m3d-place="' + esc(p.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(p.label) + '</button>';
    }).join('');
  }
  function m3dqPaint() {
    var s = V3.slot, side = s && s.querySelector('#m3d-side'), pl = s && s.querySelector('.m3d-places'), h = m3dqSide(V3.mode);
    if (side && side.innerHTML !== h) { side.innerHTML = h; }
    if (pl) { m3dPutTags(pl, m3dqTagsHtml()); }
  }
  function m3dqAsk(n) { var q = n && n.closest && n.closest('.m3dform .q[data-q],.m3dform .picks'); return q && app.contains(q) ? q : null; }
  // the question under the pointer, else the one with the focus, else the place chosen
  function m3dqNow() {
    var n = m3dqPlaces(V3.over && app.contains(V3.over) ? V3.over : m3dqAsk(document.activeElement));
    return n.id || !V3.sel ? n : {id: '', at: V3.sel === M.mill_places.off.id ? [] : [V3.sel].concat(V3.selAlso)};
  }
  function m3dqLive() { var s = V3.on && V3.slot; return s && (V3.mode === 'see' || V3.mode === 'rolling') && app.contains(s) && s.getAttribute('data-m3d-state') === 'ready' ? s : null; }
  function m3dqLight() {
    var s = m3dqLive(); if (!s) { return; }
    var n = m3dqNow(), was = s.getAttribute('data-m3dq-for'), at = n.at.join(' ');
    s.setAttribute('data-m3dq-for', n.id); s.setAttribute('data-m3dq-places', at);
    if ((was === n.id && n.id) || [V3.hi].concat(V3.also).filter(Boolean).join(' ') === at) { return; }
    V3.hi = n.at[0] || null; V3.also = n.at.slice(1); s.setAttribute('data-m3d-place', V3.hi || '');
    m3dColours(); m3dDraw();
  }
  // the last of the two counts: a question reached with Tab wins over a pointer that rests on another
  // (the browser sends a mouseover without a move when the page scrolls or is redrawn under it), until
  // the pointer is moved again: also when it is moved within the question it came to rest on, which
  // sends no mouseover at all
  // lit where the focus stops (m3dAsked, which also marks the tag), not at every field passed with Tab
  document.addEventListener('focusin', function () { V3.over = null; });
  var m3dqOutT = null;
  document.addEventListener('focusout', function () { if (m3dqLive()) { clearTimeout(m3dqOutT); m3dqOutT = setTimeout(m3dqLight, 170); } });
  document.addEventListener('mousemove', function (e) {
    if (!m3dqLive()) { return; }
    var q = m3dqAsk(e.target);
    if (q !== V3.over) { V3.over = q; m3dqLight(); }
  });
  function m3dqMounted(slot) {
    if (V3.from === 'view') { V3.entries = m3dqEntries(V3.sel); m3dMarkForm(); }
    var see = V3.mode === 'see', d = V3.dims, n = m3dqNow(), what = see ? m3dqWhat() : null;
    var bands = see && !isSetup() && faultKind() === 'bands' && val('orientation') === 'longitudinal' ? m3dqBandsMm() : [], bw = m3dqVal('band_width');
    m3dShow(slot, {place: n.at[0], also: n.at.slice(1), seen: what, tags: see ? [] : m3dqTags(),
      bands: bands.map(function (mm) { return {x_m: d.L / 2 + d.zo - d.W / 2 + mm / 1000, width_m: isNum(bw) ? bw / 1000 : null}; }),
      data: {'data-m3dq-for': n.id, 'data-m3dq-places': n.at.join(' '), 'data-m3dq-width': String(Math.round(d.W * 1000)), 'data-m3dq-coils': Math.round(d.Ru * 2000) + ' ' + Math.round(d.Rr * 2000)}});
    m3dqPaint();
  }
  // an answer changed (typed, chosen or placed on a drawing): the picture follows shortly after
  var m3dqWait = null;
  function m3dqSoon() {
    if (!V3.on || S.view !== 'input') { return; }
    clearTimeout(m3dqWait);
    m3dqWait = setTimeout(function () { if (m3dqLive()) { m3dMount(); } }, 250);
  }

  // ------------------------------------------------------------------ drawn on the exit strip
  // the point s metres after the gap on the exit strip, and the angle of the strip there
  function m3dqAt(P, len, s) {
    var j = 0; while (j < len.seg.length - 1 && s > len.seg[j]) { s -= len.seg[j]; j += 1; }
    var a = P[j], b = P[j + 1], f = Math.max(0, Math.min(1, s / len.seg[j]));
    return {x: a[0] + (b[0] - a[0]) * f, y: a[1] + (b[1] - a[1]) * f, t: Math.atan2(b[1] - a[1], b[0] - a[0])};
  }
  // n lines across the strip as one mesh: line(k, u) is the way from the gap at u (0 to 1) across the width
  function m3dqLines(n, cols, line, lift) {
    var T = window.THREE, d = V3.dims, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), g = new T.PlaneGeometry(1, 1, cols - 1, 2 * n - 1), pos = g.attributes.position, idx = [], half = 0.008;
    for (var k = 0; k < n; k++) {
      for (var i = 0; i < cols; i++) {
        var u = i / (cols - 1), s = line(k, u), z = d.zo + (u - 0.5) * d.W * 0.96;
        [-half, half].forEach(function (e, r) { var q = m3dqAt(P, len, Math.max(0, Math.min(len.total, s + e))); pos.setXYZ((2 * k + r) * cols + i, q.x - Math.sin(q.t) * lift, q.y + Math.cos(q.t) * lift, z); });
        if (i) { var a = 2 * k * cols + i, b = a + cols; idx.push(a - 1, b - 1, a, b - 1, b, a); }
      }
    }
    g.setIndex(idx); pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
  // small round spots at [s, z] on the strip
  function m3dqSpots(at, r, mat) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 14), mat, at.length), mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler();
    at.forEach(function (p, i) { var o = m3dqAt(P, len, p[0]); e.set(0, 0, o.t); q.setFromEuler(e); im.setMatrixAt(i, mx.compose(new T.Vector3(o.x - Math.sin(o.t) * 0.008, o.y + Math.cos(o.t) * 0.008, p[1]), q, new T.Vector3(r, 0.003, r))); });
    im.frustumCulled = false;
    return im;
  }
  // flat dark strokes on the strip: {s, z, len, wide, high, turn (from along the strip)}
  function m3dqStrokes(list, mat) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 18), mat, list.length), mx = new T.Matrix4(), q = new T.Quaternion(), r = new T.Quaternion(), e = new T.Euler();
    list.forEach(function (p, i) {
      var o = m3dqAt(P, len, p.s); e.set(0, 0, o.t); q.setFromEuler(e); e.set(0, p.turn || 0, 0); q.multiply(r.setFromEuler(e));
      im.setMatrixAt(i, mx.compose(new T.Vector3(o.x - Math.sin(o.t) * 0.008, o.y + Math.cos(o.t) * 0.008, p.z), q, new T.Vector3(p.len / 2, p.high || 0.003, p.wide / 2)));
    });
    im.frustumCulled = false;
    return im;
  }
  function m3dqSeen(slot, w) {
    var key = w ? JSON.stringify(w) : '';
    if (V3.seenKey !== key) {
      if (V3.seen) { V3.root.remove(V3.seen); m3dFree(V3.seen); V3.mats = V3.mats.filter(function (x) { return !x.seen; }); }
      V3.seen = null; V3.seenKey = key; V3.seenAt = null;
      if (w) { m3dqDraw(w); }
    }
    Object.keys(slot.dataset).forEach(function (n) { if (/^m3dqS[A-Z]/.test(n)) { delete slot.dataset[n]; } });
    slot.setAttribute('data-m3dq-seen', w ? w.kind : '');
    if (V3.seenAt) { Object.keys(V3.seenAt).forEach(function (n) { slot.setAttribute('data-m3dq-s-' + n, String(V3.seenAt[n])); }); }
  }
  function m3dqDraw(w) {
    var T = window.THREE, d = V3.dims, P = V3.path.slice(V3.pathGap), len = m3dLengths(P).total, g = new T.Group(), lo = d.zo - d.W / 2, hi = d.zo + d.W / 2, R = V3.run;
    var m = new T.MeshStandardMaterial({color: m3dPal().band, roughness: 0.75, side: T.DoubleSide}), sc = w.pitch_m ? m3dvDrawnMarks({pitch_m: w.pitch_m}) : null, gap = sc ? sc.gap : 0.34, n = Math.max(1, Math.floor(len / gap)), at = {};
    V3.mats.push({mat: m, role: 'band', seen: true, place: null, keep: true});
    function put(o) { o.userData.place = 'strip'; g.add(o); }
    function along(z0, z1) {
      put(new T.Mesh(m3dRibbon(P, z0, z1, 0.008), m));
      var ring = new T.Mesh(new T.CylinderGeometry(1, 1, 1, 56, 1, true), m); ring.rotation.x = Math.PI / 2; ring.scale.set(d.Rr + 0.006, z1 - z0, d.Rr + 0.006); ring.position.set(R.xR, R.yR, (z0 + z1) / 2); put(ring);
    }
    // rings and patches round the coil after the mill, on its outside
    function coil(z0, z1, arcs) {
      for (var a = 0; a < (arcs || 1); a++) {
        var c = new T.Mesh(arcs ? new T.CylinderGeometry(1, 1, 1, 20, 1, true, a * 2 * Math.PI / arcs, Math.PI / arcs) : new T.CylinderGeometry(1, 1, 1, 56, 1, true), m);
        c.rotation.x = Math.PI / 2; c.scale.set(d.Rr + 0.006, z1 - z0, d.Rr + 0.006); c.position.set(R.xR, R.yR, (z0 + z1) / 2); c.userData.place = 'rewind'; g.add(c);
      }
    }
    if (w.kind === 'rings' && w.shape) {
      var q = 0.09 * d.W;
      if (w.shape === 'coil_whole') { coil(lo, hi, 5); at.lines = 5; }                 // broken up, so that the coil is still seen
      else if (w.shape === 'coil_lane') { coil(d.zo + 0.1 * d.W, d.zo + 0.1 * d.W + q); at.lines = 1; }
      else if (w.shape === 'coil_edges') { coil(lo, lo + q); coil(hi - q, hi); at.lines = 2; }
      else {
        var np = 22, im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 14), m, np), mx = new T.Matrix4(), qt = new T.Quaternion(), up = new T.Vector3(0, 1, 0), v = new T.Vector3();
        for (var ip = 0; ip < np; ip++) {
          var ap = 2 * Math.PI * ((ip * 0.618034 + 0.1) % 1); v.set(Math.cos(ap), Math.sin(ap), 0); qt.setFromUnitVectors(up, v);
          im.setMatrixAt(ip, mx.compose(new T.Vector3(R.xR + v.x * (d.Rr + 0.004), R.yR + v.y * (d.Rr + 0.004), lo + d.W * (0.08 + 0.84 * ((ip * 0.754878 + 0.3) % 1))), qt, new T.Vector3(0.045, 0.006, 0.045)));
        }
        im.frustumCulled = false; im.userData.place = 'rewind'; g.add(im); at.lines = np;
      }
    }
    else if (w.kind === 'along') { [0.25, 0.5, 0.75].forEach(function (u) { var z = lo + u * d.W; along(z - 0.012 * d.W, z + 0.012 * d.W); }); at.lines = 3; }
    else if (w.kind === 'edges') {
      var e = Math.max(0.03, 0.08 * d.W);
      along(hi - e, hi); if (w.sides !== 'one') { along(lo, lo + e); }
      at.edges = w.sides === 'one' ? 1 : 2;
    } else if (w.kind === 'rings') {
      // three rings on each end face of the coil after the mill
      [-1, 1].forEach(function (s) { [0.3, 0.6, 0.9].forEach(function (f) {
        var tube = Math.max(0.008, 0.045 * (d.Rr - d.cr)), t = new T.Mesh(new T.TorusGeometry(d.cr + (d.Rr - d.cr) * f, tube, 8, 64), m);
        t.scale.z = 0.4; t.position.set(R.xR, R.yR, d.zo + s * (d.W / 2 + 0.006)); t.userData.place = 'rewind'; g.add(t);
      }); });
      at.lines = 3;
    } else if (w.kind === 'dots' && w.shape === 'along') {
      [0.2, 0.36, 0.55, 0.78].forEach(function (u) { var z = lo + u * d.W; along(z - 0.006 * d.W, z + 0.006 * d.W); }); at.lines = 4;
    } else if (w.shape === 'line') {
      along(d.zo + 0.17 * d.W, d.zo + 0.19 * d.W); at.lines = 1;       // wide enough to be one line in the small picture
    } else if (w.kind === 'scratches' || w.kind === 'folds') {
      // short strokes, few of them, spread over the strip; the same places every time
      var fold = w.kind === 'folds', many = fold ? 5 : 16, turn = w.shape === 'angled' ? 0.6 : w.shape === 'across' ? Math.PI / 2 : 0, size = w.shape === 'across' ? 0.7 * d.W : fold ? 0.34 : 0.13, parted = w.shape === 'split', list = [];
      for (var i = 0; i < many; i++) {
        list.push({s: len * (fold ? 0.12 + 0.68 * (i + 0.5) / many : 0.06 + 0.86 * ((i * 0.618034 + 0.2) % 1)), z: w.shape === 'across' ? d.zo : lo + d.W * (0.16 + 0.68 * ((i * 0.754878 + 0.3) % 1)), len: size * (fold ? 1 : 0.7 + 0.6 * ((i * 0.41) % 1)), wide: fold ? 0.024 : 0.011, high: fold ? 0.012 : 0.003, turn: turn});
      }
      // the foil parted along the fold: its two edges, a little apart
      if (parted) { list = [].concat.apply([], list.map(function (p) { return [-1, 1].map(function (e) { return Object.assign({}, p, {z: p.z + e * 0.022, wide: 0.012}); }); })); }
      put(m3dqStrokes(list, m)); at.lines = list.length;
    } else if (w.kind === 'holes' || w.kind === 'irregular' || w.kind === 'dots') {
      var spots = [], k;
      if (w.kind === 'holes' && sc) { for (k = 0; k < n; k++) { spots.push([(k + 0.5) * gap, d.zo]); } }
      else { for (k = 0; k < 46; k++) { spots.push([len * ((k * 0.618034 + 0.13) % 1), lo + d.W * (0.06 + 0.88 * ((k * 0.754878 + 0.3) % 1))]); } }
      put(m3dqSpots(spots, w.kind === 'holes' ? 0.022 : 0.03, m)); at.lines = spots.length;
    } else {
      var skew = 0.4 * d.W, f = {across: function () { return 0; }, diagonal: function (u) { return (u - 0.5) * 2 * skew; }, chevron: function (u) { return skew * (0.5 - Math.abs(2 * u - 1)); }}[w.kind] || function () { return 0; };
      [0.008].concat(w.faces === 'both' ? [-0.008] : []).forEach(function (lift) { put(new T.Mesh(m3dqLines(n, w.kind === 'across' ? 2 : 17, function (k, u) { return (k + 0.5) * gap + f(u); }, lift), m)); });
      at.lines = n; at.faces = w.faces === 'both' ? 2 : 1;
    }
    if (w.shape) { at.shape = w.shape; }
    if (sc) { at.pitch = w.pitch_m; at.gap = gap; at.every = sc.every; }
    V3.seenAt = at; V3.seen = g; V3.root.add(g);
  }

  // ------------------------------------------------------------------ the result of holes, edge faults and the kinds after them
  function m3dfResult(sum) { return !!sum && !!sum.fault_kind && !!sum.fault_view; }
  function m3dfLive() { return V3.on && M.mill_places; }
  function m3dfName(r) {
    if (!m3dfLive()) { return '<strong>' + esc(r.name) + '</strong>'; }
    return '<button type="button" class="btn link m3df-pick" data-m3df="' + esc(r.id) + '" aria-pressed="' + (V3.fault === r.id ? 'true' : 'false') + '" title="Show its place on the mill"><strong>' + esc(r.name) + '</strong></button>';
  }
  // the cause shown: the one selected, else the one that fits best; none when the answers single out none
  // while the spacing is drawn, its own cause
  function m3dfCause(sum) { var mk = m3dvOn(sum) === 'marks' ? m3dvData(sum, 'marks').cause : null, id = mk || V3.fault || sum.fault_view.best_id; return sum.fault_view.rows.filter(function (r) { return r.id === id; })[0] || null; }
  function m3dfPlace(sum, c) {
    var mk = m3dvIds(sum).indexOf('marks') >= 0 ? m3dvData(sum, 'marks') : null;
    return mk && mk.available && mk.cause === c.id ? mk.place : M.mill_places.fault_causes[c.id];       // the roll whose turn the spacing fits, else the table
  }
  function m3dfCard(sum) {
    var rid = String(S.run && S.run.id), k = m3dqKind(sum.fault_kind, m3dfGet), w = m3dWords(), bar = m3dvBar(sum);
    if (V3.mode !== 'result' || V3.runId !== rid) { V3.runId = rid; V3.fault = null; m3dvForget(); bar = m3dvBar(sum); }
    return '<section class="card noprint m3dcard" id="onmill"><h2>' + esc(w.card) + '</h2>' +
      '<p class="howto">Orange is the part where the selected cause sits' + (k && k.draw !== 'none' ? ', dark is the fault' : '') + '. Select a cause in the shortlist to move it.</p>' + (m3dvIds(sum).indexOf('values') >= 0 ? m3dvalHow() : '') +
      '<div class="m3d m3df" data-m3d="result" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the selected cause">' + m3dLegend(k && k.draw !== 'none' ? k.legend : false) +
      '<div class="m3d-grid">' + (bar ? '<div class="m3ds-bar" data-m3dv-part="bar">' + bar + '</div>' : '') + m3dStage(true) + '<div class="m3d-side" id="m3d-side">' + m3dfSide(sum) + '</div></div>' + m3dHonest(w.motion) + '</div></section>';
  }
  function m3dfSide(sum) {
    var c = m3dfCause(sum), h = m3dvPanel(sum), s = m3dfSeen(sum);
    var own = m3dqKind(sum.fault_kind, m3dfGet), drawn = own && own.note ? '<p class="small">' + esc(own.note) + '</p>' : '';
    if (!c) { return h + '<p>Your answers do not single out one cause. Select one in the shortlist to see its place.</p>' + drawn; }
    var id = m3dfPlace(sum, c), p = id && m3dPlace(id);
    h += '<p class="small soft m3d-for">' + (V3.fault === c.id || c.id !== sum.fault_view.best_id ? 'Selected cause' : 'Best-fitting cause') + '</p><h3>' + esc(c.name) + '</h3><p>' + esc(c.standing_words) + '</p>' +
      '<p>Where on the mill: <strong>' + esc(p ? p.label : 'not placed') + '</strong>.' + (id === M.mill_places.off.id ? ' It comes from a place that is not drawn here.' : '') + '</p>';
    if (s && s.kind === 'edges') { h += '<p class="small">' + (s.sides === 'one' ? 'One edge is drawn dark: which one is not asked.' : s.sides ? 'Both edges are drawn dark.' : 'Both edges are drawn dark: you did not say which.') + ' Wider than to scale.' + '</p>'; }
    if (s && s.kind === 'holes') { h += '<p class="small">' + (s.pitch_m ? 'Holes drawn at the spacing you entered, in the middle of the strip.' : 'The holes are drawn anywhere on the strip.') + '</p>'; }
    return h + drawn + '<p class="small soft">' + esc(m3dWords().published) + '</p>';
  }
  function m3dfGet(id) { return (S.runAnswers && S.runAnswers.values || {})[id]; }
  function m3dfSeen(sum) {
    return m3dqFault(sum.fault_kind, m3dfGet, m3dqPitch(m3dfGet('pitch_observations'), m3dfGet('exit_speed')));
  }
  function m3dfShow(sum) {
    var c = m3dfCause(sum), id = c ? m3dfPlace(sum, c) : null, on = id && id !== M.mill_places.off.id;
    m3dfRows();
    return {place: on ? id : null, name: on ? c.name : '', seen: m3dfSeen(sum), data: {'data-m3d-cause': c ? c.id : '', 'data-m3df-at': id || ''}};
  }
  function m3dfRows() {
    var c = m3dfCause(S.summary);
    app.querySelectorAll('[data-m3df]').forEach(function (b) {
      var on = !!c && b.getAttribute('data-m3df') === c.id;
      b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.closest('li').classList.toggle('m3df-here', on);
    });
  }
  document.addEventListener('click', function (e) {
    var t = V3.on && e.target.closest && e.target.closest('button[data-m3df]');
    if (!t || !m3dfResult(S.summary)) { return; }
    V3.fault = t.getAttribute('data-m3df');
    if (V3.show) { V3.show = ''; V3.val = ''; }           // the overlay has a part of its own: the cause selected is shown instead
    m3dfRows();
    if (!V3.r || !V3.root || V3.mode !== 'result' || !V3.slot) { return; }
    var bar = V3.slot.querySelector('[data-m3dv-part="bar"]'), side = V3.slot.querySelector('#m3d-side'), c = m3dfCause(S.summary), p = m3dPlace(m3dfPlace(S.summary, c));
    if (bar) { bar.innerHTML = m3dvBar(S.summary); }
    side.innerHTML = m3dfSide(S.summary); side.scrollTop = 0;
    m3dShow(V3.slot, m3dShowCause(S.summary)); m3dColours(); m3dDraw(); m3dPin();
    announce(c.name + ': ' + (p ? p.label : 'not placed') + '.');
  });
  // ------------------------------------------------------------------ the 3D view: the mill running while a run computes (issue 97)
  // With the switch on, the waiting view shows the steps of the run beside today's words (its names,
  // and which one the engine says it is in: st.stage) and, below them, the mill with the strip
  // running and the parts of that step lit (band_plain.MILL_STAGES). Nothing is guessed: no pass, no
  // share done, no value. The picture comes only when a run takes long enough to look at it, so that a
  // short run does not flash. With the switch off nothing of this is drawn.
  var M3DW_AFTER_S = 2.5, M3DW_SHORT_S = 4.5;
  V3.wait = null;                              // {st: the last answer about the run shown, id, answers: its answers, asked}
  function m3dwOn(st) { return !!(V3.on && M.mill_places && st && st.stage && st.stage.list.length); }
  function m3dwClass(st) { return m3dwOn(st) ? ' m3dw' : ''; }
  function m3dwOpen(st) { return m3dwOn(st) ? '<div class="m3dw-cols"><div class="m3dw-main">' : ''; }
  function m3dwClose(st) {
    if (!m3dwOn(st)) { return ''; }
    return '</div><div class="m3dw-side"><h3 id="m3dw-h">' + esc(m3dWords().steps) + '</h3><ol class="m3dw-steps" aria-labelledby="m3dw-h">' + st.stage.list.map(function (s) {
      return '<li data-stage="' + esc(s.id) + '"><span class="m3dw-dot" aria-hidden="true"></span><span>' + esc(s.name) + '<span class="sr" data-said></span></span></li>';
    }).join('') + '</ol><div class="m3dw-at"></div></div></div>';
  }
  function m3dwStage(st) { return st.stage.index === null ? null : st.stage.list[st.stage.index]; }
  function m3dwPlaces(s) { var x = s && M.mill_places.stages[s.id]; return x ? x.places.filter(function (p) { return p !== M.mill_places.off.id; }) : []; }
  // the wait before the picture: 2.5 s; a run whose like took less than 4.5 s is let finish first
  function m3dwDue(st) {
    var full = st.estimate && isNum(st.estimate.full_s) ? st.estimate.full_s : null, el_ = isNum(st.run.elapsed_s) ? st.run.elapsed_s : 0;
    return st.run.status === 'running' && el_ >= (full !== null && full < M3DW_SHORT_S ? full + 2 : M3DW_AFTER_S);
  }
  // each answer about the run: the step it is in, and the picture once it is worth it
  function m3dwTick(st) {
    var id = st.run.id, w = V3.wait;
    if (!w || w.id !== id) { w = V3.wait = {id: id, asked: false, answers: null, said: null}; }
    w.st = st;
    var box = app.querySelector('.m3dw-steps');
    if (!m3dwOn(st) || !box) { return; }
    var now = st.stage.index;
    box.querySelectorAll('li').forEach(function (li, i) {
      var k = now === null || i > now ? '' : i === now ? 'now' : 'done';
      if ((li.getAttribute('data-k') || '') === k) { return; }
      li.setAttribute('data-k', k);
      if (k === 'now') { li.setAttribute('aria-current', 'step'); } else { li.removeAttribute('aria-current'); }
      li.querySelector('[data-said]').textContent = k === 'done' ? ' (done)' : k === 'now' ? ' (now)' : '';
    });
    if (now !== null && w.said !== now) {
      if (w.said !== null) { announce('Step ' + (now + 1) + ' of ' + st.stage.list.length + ': ' + st.stage.list[now].name + '.'); }
      w.said = now;
    }
    if (app.querySelector('.m3dw-at .m3d')) { m3dwShow(); return; }
    if (!m3dwDue(st) || w.asked) { return; }
    // drawn from the answers of this run, not from those of the form or of the last result
    w.asked = true;
    api('GET', '/api/runs/' + id + '/answers.json').then(function (r) {
      w.asked = false;
      if (r.status === 0) { return; }            // not reached: asked again with the next answer
      if (r.status === 200) { w.answers = r.data.answers; }
      var at = app.querySelector('.m3dw-at');
      if (!at || at.firstChild || V3.wait !== w || !m3dwOn(w.st) || !m3dwStage(w.st)) { return; }
      at.innerHTML = '<div class="m3d" data-m3d="run" data-m3d-state="loading" role="group" aria-label="The mill in 3D while the run computes">' + m3dStage(true) +
        '<p class="m3dw-line"></p><p class="small soft m3dw-note"></p>' + m3dHonest(m3dWords().motion) + '</div>';
      m3dwWords(); m3dMount();
    }).catch(pageFailed);
  }
  function m3dwWords() {
    var s = m3dwStage(V3.wait.st), line = app.querySelector('.m3dw-line'), note = app.querySelector('.m3dw-note'), w = m3dWords();
    if (!s || !line) { return; }
    var names = m3dwPlaces(s).map(function (p) { var l = m3dPlace(p).label; return l.charAt(0).toLowerCase() + l.slice(1); }).join(', ');
    var a = M.mill_places.stages[s.id].line, b = w.no_result + ' ' + (names ? w.stage_lit.replace('{places}', names) : w.stage_unlit);
    if (line.textContent !== a) { line.textContent = a; }
    if (note.textContent !== b) { note.textContent = b; }
  }
  // what the model shows: the parts of the step, nothing else
  function m3dwData() {
    var s = m3dwStage(V3.wait.st), at = m3dwPlaces(s);
    return {place: at[0], also: at.slice(1), data: {'data-m3dw-stage': s ? s.id : '', 'data-m3dw-places': at.join(' ')}};
  }
  function m3dwShow() {
    m3dwWords();
    var s = m3dwStage(V3.wait.st);
    if (!s || !V3.slot || V3.mode !== 'run' || !app.contains(V3.slot) || V3.slot.getAttribute('data-m3dw-stage') === s.id) { return; }
    m3dShow(V3.slot, m3dwData()); m3dColours(); m3dDraw();
  }
  // the switch turned on or off while a run is waited for
  function m3dwRedraw() { if (V3.wait && document.getElementById('elapsed')) { renderRunning(V3.wait.st); } }
  // ------------------------------------------------------------------ the 3D view: the computed values where they act (issue 97)
  // "Computed values" of "Show": the values the result holds for the pass shown (summary mill_values;
  // band_plain._mill_values), each drawn at its place by the table band_plain.MILL_VALUES (sent as
  // meta.mill_places.values: glyph, direction, unit, what to look for) and listed in the panel. The
  // length of an arrow compares values of one kind within this result (the passes of the route); the
  // longest of each kind is named above the picture. Directions are the table's; a value below zero
  // turns its arrow round. Force, tensions, speeds and slip are drawn at once, the others when they are
  // selected. Nothing is worked out here but the lengths of the arrows.
  M3DV_GO.values = 'values';
  M3DV_VIEWS.values = {az: -0.17, el: 0.24, parts: ['work_rolls', 'backup_rolls', 'stand'], hold: true};
  M3DV_VIEWS.coil = {az: 0.35, el: 0.16, parts: ['rewind']};
  var M3DVAL_GO = {coil_pressure: 'coil', drive_power: 'whole'}, M3DVAL_LONG = {tension: 1.0, speed: 0.95}, M3DVAL_STEP = 2600;
  // the table has one row more for each value beside the published causes (fault_values): a plate at its part
  function m3dvalRow(id) { return M.mill_places.values.concat(M.mill_places.fault_values).filter(function (v) { return v.id === id; })[0]; }
  function m3dvalOf(d, id) { return d.values.filter(function (v) { return v.id === id; })[0] || null; }
  function m3dvalText(id, x) { var q = m3dvalRow(id); return (x * q.per + q.add < 0 ? '−' : '') + sig(Math.abs(x * q.per + q.add), q.digits) + ' ' + q.unit; }
  function m3dvalWords(v) { return m3dvalText(v.id, v.value) + (isNum(v.stress_pa) ? ' (' + m3dvSigned(v.stress_pa / 1e6).replace('+', '') + ' MPa)' : ''); }
  // the view that shows a value: its own, else by the part it belongs to
  function m3dvalView(id) { return M3DVAL_GO[id] || (S.summary.fault_kind && {rewind: 'coil', gauge: 'exit'}[m3dvalRow(id).place]) || 'values'; }
  function m3dvalHow() { return '<p class="howto m3dval-how">' + esc(m3dWords().values_how) + '</p>'; }
  // the longest arrow of each kind: {kind: {most, id, pass}}, over every pass of this result
  function m3dvalScale(sum) {
    var out = {}, of = m3dsResult(sum) ? sum.setup_view.passes.map(function (p) { return {name: m3dsName(p), d: p.mill_values}; }) : [{name: '', d: ((sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill_values}];
    of.forEach(function (p) {
      ((p.d || {}).values || []).forEach(function (v) {
        var k = m3dvalRow(v.id).kind, x = Math.abs(v.value);
        if (k && x > 0 && (!out[k] || x > out[k].most)) { out[k] = {most: x, id: v.id, pass: p.name}; }
      });
    });
    return out;
  }
  function m3dvalDrawn(d, id) { var q = m3dvalRow(id); return !!m3dvalOf(d, id) && (q.shown || V3.val === id); }
  // above the picture: what the length of an arrow means
  function m3dvalLegend(sum) {
    if (m3dvOn(sum) !== 'values') { return ''; }
    var d = m3dvData(sum, 'values'), sc = m3dvalScale(sum), w = m3dWords();
    if (sum.fault_kind && !(V3.val && m3dvalRow(V3.val).kind)) { return ''; }       // no arrow is drawn
    return '<p class="m3dval-scale"><b>' + esc(w.values_scale) + ':</b> ' + M.mill_places.value_kinds.filter(function (k) { return sc[k.id] && d.values.some(function (v) { return m3dvalRow(v.id).kind === k.id && m3dvalDrawn(d, v.id); }); }).map(function (k) {
      var s = sc[k.id];
      return '<span data-m3dval-kind="' + k.id + '"><i style="background:var(' + k.token + ')" aria-hidden="true"></i>' + esc(k.label) + ', longest = ' + (s.pass ? esc(s.pass) + ', ' : '') + esc(m3dvalText(s.id, s.most)) + '</span>';
    }).join('; ') + '. ' + esc(w.values_scale_note) + '</p>';
  }
  // the panel: the hints, the values (the way in for the keyboard), what is missing
  M3DV_WORDS.values = function (sum, d) {
    var w = m3dWords(), by = {};
    d.missing.forEach(function (x) { (by[x.reason] = by[x.reason] || []).push(m3dvalRow(x.id).name); });
    var tok = {}; M.mill_places.value_kinds.forEach(function (k) { tok[k.id] = k.token; });
    return (d.hints.length ? '<ul class="m3dval-hints">' + d.hints.map(function (h) {
      return '<li data-m3dval-hint="' + esc(h.id) + '"><b>' + esc(h.text) + '</b><details class="small"><summary>' + esc(w.values_why) + '</summary>' + esc(h.why) + ' ' + esc(w.values_hint) + '</details></li>';
    }).join('') + '</ul>' : '') + '<ul class="m3dval-list" aria-label="' + esc(w.values) + '">' + d.values.map(function (v) {
      var q = m3dvalRow(v.id), on = V3.val === v.id, warn = d.hints.some(function (h) { return h.quantity === v.id; });
      return '<li' + (on ? ' class="on"' : '') + '><button type="button" data-m3dval="' + v.id + '" aria-pressed="' + (on ? 'true' : 'false') + '"><i style="background:var(' + (tok[q.kind] || (v.id === 'forward_slip' ? tok.speed : '--m3-v-other')) + ')" aria-hidden="true"></i><span>' + esc(q.name) + (warn ? ' <span class="m3d-mark" aria-hidden="true">!</span><span class="sr"> (see the hint)</span>' : '') + '</span><b>' + esc(m3dvalWords(v)) + '</b></button>' +
        (on ? '<div class="small m3dval-more"><p><strong>' + esc(w.values_look) + ':</strong> ' + esc(q.look) + '</p>' + (v.unreliable ? '<p>' + esc(w.values_slip) + '</p>' : '') + [v.derived, v.note].map(function (t) { return t ? '<p>' + esc(t) + '</p>' : ''; }).join('') +
          (v.points ? '<p>' + v.points.map(function (p) { return esc(v.points[0] === p ? cap(p.at) : p.at) + ' ' + esc(m3dvalText(v.id, p.pressure_pa)); }).join(', ') + '.</p>' : '') + (isNum(v.entry_thickness_m) && isNum(v.exit_thickness_m) ? '<p>From ' + esc(gauge(v.entry_thickness_m)) + ' to ' + esc(gauge(v.exit_thickness_m)) + '.</p>' : '') + '<p class="soft">Drawn: ' + esc(q.direction) + '</p></div>' : '') + '</li>';
    }).join('') + '</ul>' + (d.missing.length ? '<p class="small" data-m3dval-missing="1"><strong>' + esc(w.values_missing) + ':</strong> ' + Object.keys(by).map(function (r) { return esc(by[r].map(function (n, i) { return i ? n.charAt(0).toLowerCase() + n.slice(1) : n; }).join(', ')) + ' (' + esc(r) + ')'; }).join('; ') + '.</p>' : '') +
      '<p class="small">' + esc(w.values_note) + '</p>';
  };

  // ------------------------------------------------------------------ the glyphs
  function m3dvalMat(ov, token, faint) {
    var T = window.THREE, k = token + (faint ? '|f' : '');
    if (!ov.ink[k]) {
      var c = new T.Color(m3dTok(token));
      ov.ink[k] = new T.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: 0.35, roughness: 0.8, metalness: 0, side: T.DoubleSide, transparent: !!faint, opacity: faint ? 0.5 : 1});
    }
    return ov.ink[k];
  }
  // a piece of a ring about the z axis, from the x axis on (the library is served without a torus)
  function m3dvalArc(R, r, angle) {
    var g = new window.THREE.PlaneGeometry(1, 1, 40, 8), pos = g.attributes.position;
    for (var j = 0; j <= 8; j++) { for (var i = 0; i <= 40; i++) {
      var a = angle * i / 40, b = 2 * Math.PI * j / 8, q = R + r * Math.cos(b); pos.setXYZ(j * 41 + i, q * Math.cos(a), q * Math.sin(a), r * Math.sin(b));
    } }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
  M3DV_BUILD.values = function (ov, sum, d) {
    var T = window.THREE, D = V3.dims, sc = m3dvalScale(sum), tok = {}, arrows = 0, turned = [], drawn = [];
    M.mill_places.value_kinds.forEach(function (k) { tok[k.id] = k.token; });
    ov.ink = {}; ov.pale = true; ov.vals = []; ov.boxes = [];
    var gC = new T.CylinderGeometry(1, 1, 1, 14), gH = new T.CylinderGeometry(0, 1, 1, 20), gB = new T.BoxGeometry(1, 1, 1), none = new T.MeshBasicMaterial({visible: false}), up = new T.Vector3(0, 1, 0);
    var zw = D.L / 2 + 0.3, hx = Math.max(D.rb, D.rb2) + 0.1, post = 0.18, yW = D.rw + 0.003, yB = yW + D.rw + D.rb, yTop = yB + D.rb + 0.42, yBot = -(yW + D.rw + 2 * D.rb2) - 0.3;
    var zF = zw + 0.22, x0 = hx + post + 0.08, zS = D.zo + D.W / 2 + 0.1, zT = D.zo + D.W * 0.25;
    var longF = 0.85 * yTop;
    function vec(x, y, z) { return new T.Vector3(x, y, z); }
    function ink(id, token) { return m3dvalMat(ov, V3.val === id ? '--orange' : token, (m3dvalOf(d, id) || {}).unreliable); }
    function put(g, m, id, pos, scale, dir) {
      var o = new T.Mesh(g, m); o.position.copy(pos); o.scale.copy(scale); if (dir) { o.quaternion.setFromUnitVectors(up, dir); }
      o.userData.val = id; ov.group.add(o); return o;
    }
    function box(id, m, x, y, z, w, h, t) { put(gB, m, id, vec(x, y, z), vec(w, h, t)); }
    // an arrow from a point: its length is the value's, whatever the head needs
    function arrow(id, m, from, dir, len, thick) {
      var k = Math.min(1, len / 0.22) * (thick || 1), h = Math.min(0.15 * (thick || 1), len * 0.55), end = from.clone().addScaledVector(dir, len), mid = from.clone().addScaledVector(dir, len / 2);
      if (len < 1e-4) { return end; }
      put(gC, m, id, from.clone().addScaledVector(dir, (len - h) / 2), vec(0.02 * k, len - h, 0.02 * k), dir);
      put(gH, m, id, from.clone().addScaledVector(dir, len - h / 2), vec(0.056 * k, h, 0.056 * k), dir);
      put(gC, none, id, mid, vec(0.075, len + 0.06, 0.075), dir);
      ov.boxes.push({id: id, pts: [from, end]}); arrows += 1;
      return end;
    }
    function tag(id, p, text, full) { ov.vals.push({id: id, p: p, short: text, text: full || m3dvalRow(id).short + ' ' + text, sel: V3.val === id, faint: !!(m3dvalOf(d, id) || {}).unreliable}); }
    // the length of a value: a share of the longest of its kind
    function len(id, most) { var v = m3dvalOf(d, id), s = sc[m3dvalRow(id).kind]; return s ? Math.abs(v.value) / s.most * most : 0; }
    function sign(id) { if (m3dvalOf(d, id).value < 0) { turned.push(id); return -1; } return 1; }
    function on(id) { var y = m3dvalDrawn(d, id); if (y) { drawn.push(id); } return y; }
    function val(id) { return m3dvalText(id, m3dvalOf(d, id).value); }
    if (on('roll_force')) {
      var mf = ink('roll_force', tok.force), lf = len('roll_force', longF), sf = sign('roll_force'), tip = null;
      [1, -1].forEach(function (s) { var a = sf > 0 ? 0.03 : 0.03 + lf, e = arrow('roll_force', mf, vec(0, s * a, zF), vec(0, s * sf, 0), lf, 1.35); if (s > 0) { tip = vec(0, Math.max(e.y, a) * 0.8, zF); } });
      tag('roll_force', tip, val('roll_force'));
      if (V3.val === 'roll_force') {       // on through the backup rolls into the housing
        var t = 0.014, yu = yTop + 0.12, yd = yBot - 0.12, xp = hx + post / 2, za = zw + 0.17;
        [[0, (lf + yu) / 2, t, Math.max(0, yu - lf)], [0, (yd - lf) / 2, t, Math.max(0, -yd - lf)], [0, yu, 2 * xp, t], [0, yd, 2 * xp, t], [-xp, (yu + yd) / 2, t, yu - yd], [xp, (yu + yd) / 2, t, yu - yd]].forEach(function (b) { box('roll_force', mf, b[0], b[1], za, b[2], b[3], t); });
      }
    }
    [['tension_entry', -1], ['tension_exit', 1]].forEach(function (x) {
      if (!on(x[0])) { return; }
      var l = len(x[0], M3DVAL_LONG.tension), s = sign(x[0]), a = x[1] * (s > 0 ? x0 : x0 + l), v = m3dvalOf(d, x[0]);
      arrow(x[0], ink(x[0], tok.tension), vec(a, 0.1, zT), vec(x[1] * s, 0, 0), l, 1.2);
      tag(x[0], vec(x[1] * (x0 + l * 0.6), 0.1, zT), val(x[0]), m3dvalRow(x[0]).short + ' ' + m3dvalWords(v));
    });
    // below the strip line: the strip in, the roll surface (the lower roll's) and the strip out. The last two start at one line, so that the
    // farther one is the faster one
    var ends = {};
    [['speed_entry', -0.03], ['speed_roll', -0.23], ['speed_exit', -0.03]].forEach(function (x) {
      if (!on(x[0])) { return; }
      var l = len(x[0], M3DVAL_LONG.speed), s = sign(x[0]), a = x[0] === 'speed_entry' ? -x0 - (s > 0 ? l : 0) : x0 + (s > 0 ? 0 : l), e = arrow(x[0], ink(x[0], tok.speed), vec(a, x[1], zS), vec(s, 0, 0), l);
      ends[x[0]] = e.x; tag(x[0], vec((a + e.x) / 2, x[1], zS), val(x[0]));
    });
    if (on('forward_slip')) {
      var yS = -0.13, ms = ink('forward_slip', tok.speed), ra = ends.speed_roll, rb = ends.speed_exit, ps = vec(isNum(rb) ? rb : x0, yS, zS), sl = m3dvalOf(d, 'forward_slip');
      if (isNum(ra) && isNum(rb)) {
        [ra, rb].forEach(function (x) { box('forward_slip', ms, x, yS, zS, 0.008, 0.26, 0.02); });
        sign('forward_slip');
        // the way the strip runs ahead of the roll: from the roll's tip to the strip's
        // (the two lines are at the tips; a short way is drawn with an arrow that can still be seen)
        var way = rb < ra ? -1 : 1, ls = Math.max(0.2, Math.abs(rb - ra));
        arrow('forward_slip', ms, vec((ra + rb) / 2 - way * ls / 2, yS, zS), vec(way, 0, 0), ls, 0.85);
        ps = vec((ra + rb) / 2, yS, zS);
      }
      tag('forward_slip', ps, val('forward_slip'), m3dvalRow('forward_slip').short + ' ' + val('forward_slip') + (sl.unreliable ? ', not reliable' : ''));
    }
    if (on('roll_torque')) {
      var mt = ink('roll_torque', tok.torque), at = len('roll_torque', 1.2 * Math.PI), st = sign('roll_torque'), rr = Math.max(0.3, D.rw * 1.15), zq = zF + 0.08;
      [1, -1].forEach(function (s) {
        // on the outer side of each roll; seen from the operator side the upper roll turns to the left, the lower one to the right
        var w = s * st, c = vec(0, s * yW, zq), a0 = s * (st > 0 ? -0.1 : 1.1) * Math.PI, arc = m3dvalArc(rr, 0.024, at), o = put(arc, mt, 'roll_torque', c, vec(1, 1, 1)), ae = a0 + w * at;
        o.rotation.z = w > 0 ? a0 : a0 - at;
        put(gH, mt, 'roll_torque', vec(c.x + rr * Math.cos(ae), c.y + rr * Math.sin(ae), zq), vec(0.07, 0.16, 0.07), vec(-w * Math.sin(ae), w * Math.cos(ae), 0));
        arrows += 1;
        put(gC, none, 'roll_torque', c, vec(rr + 0.05, 0.08, rr + 0.05), vec(0, 0, 1));
        ov.boxes.push({id: 'roll_torque', pts: [vec(-rr, s * 0.05, zq), vec(rr, c.y + s * rr, zq)]});
      });
      tag('roll_torque', vec(rr, yW, zq), val('roll_torque'));
    }
    if (on('contact_length')) {
      var mc = ink('contact_length', '--m3-v-other');
      box('contact_length', mc, -0.25, 0, zF + 0.1, 0.5, 0.03, 0.03); [-0.5, 0].forEach(function (x) { box('contact_length', mc, x, 0, zF + 0.1, 0.03, 0.22, 0.03); });
      ov.boxes.push({id: 'contact_length', pts: [vec(-0.5, -0.11, zF), vec(0.02, 0.11, zF)]});
      tag('contact_length', vec(-0.5, 0.1, zF + 0.1), val('contact_length'), 'Contact length ' + val('contact_length') + ', drawn larger');
    }
    if (on('reduction')) {
      var mr = ink('reduction', '--m3-v-other'), vr = m3dvalOf(d, 'reduction'), h1 = 0.5;
      box('reduction', mr, -0.36, 0, zF + 0.1, 0.09, h1, 0.03); box('reduction', mr, 0.36, 0, zF + 0.1, 0.09, h1 * Math.max(0, 1 - vr.value), 0.03);
      ov.boxes.push({id: 'reduction', pts: [vec(-0.41, -h1 / 2, zF), vec(0.41, h1 / 2, zF)]});
      tag('reduction', vec(-0.36, h1 / 2, zF + 0.1), val('reduction'), 'Reduction ' + val('reduction') + (isNum(vr.exit_thickness_m) ? ', ' + gauge(vr.entry_thickness_m) + ' to ' + gauge(vr.exit_thickness_m) : ''));
    }
    [['drive_power', V3.anchors.drive], ['temperature_strip', vec(x0 + 0.35, 0.03, D.zo + D.W * 0.4)], ['temperature_roll', vec(0, yW + D.rw * 0.5, D.L / 2)]].forEach(function (x) { if (on(x[0])) { tag(x[0], x[1].clone(), val(x[0])); } });
    if (on('coil_pressure')) {
      var C = V3.coils.rewind, vc = m3dvalOf(d, 'coil_pressure'), mp = ink('coil_pressure', tok.pressure), zc = D.zo + D.W / 2 + 0.04, room = (C.R - C.c) * 0.42;
      vc.points.forEach(function (p, k) {
        var r = C.c + (C.R - C.c) * {core: 0, middle: 0.5, outside: 1}[p.at], l = Math.max(0, p.pressure_pa) / vc.value * room;
        [0.5, 1.17, 1.83].forEach(function (f, j) {
          var u = vec(Math.cos(f * Math.PI + k * 0.35), Math.sin(f * Math.PI + k * 0.35), 0);
          if (l > 0) { arrow('coil_pressure', mp, vec(C.x + u.x * (r + l), C.y + u.y * (r + l), zc), u.clone().negate(), l, 0.8); }
          if (!j) { tag('coil_pressure', vec(C.x + u.x * r, C.y + u.y * r, zc), m3dvalText('coil_pressure', p.pressure_pa), cap(p.at) + ' ' + m3dvalText('coil_pressure', p.pressure_pa)); }
        });
      });
    }
    M.mill_places.fault_values.forEach(function (q) { if (on(q.id)) { tag(q.id, V3.anchors[q.place].clone(), val(q.id)); } });
    if (on('stand_vibration')) {
      var mv = ink('stand_vibration', '--m3-v-other'), xv = hx + post + 0.14;
      [1, -1].forEach(function (s) { arrow('stand_vibration', mv, vec(xv, yB, zw), vec(0, s, 0), 0.34, 1.1); });
      tag('stand_vibration', vec(xv, yB + 0.1, zw), val('stand_vibration'));
    }
    // the view holds the arrows at their longest, so that it stays when the pass changes
    ov.hold = [vec(-x0 - M3DVAL_LONG.tension, 0.2, zS), vec(x0 + M3DVAL_LONG.tension, 0.2, zS), vec(-x0 - M3DVAL_LONG.tension, -0.1, zT), vec(x0 + M3DVAL_LONG.tension, -0.1, zT)];
    ov.data = {drawn: drawn.join(' '), arrows: arrows, turned: turned.join(' '), sel: V3.val && drawn.indexOf(V3.val) >= 0 ? V3.val : '', hints: d.hints.map(function (h) { return h.id; }).join(' ')};
  };
  // the plates: beside their arrows, never on one another nor on the buttons, kept off the arrows and
  // the roll gap where there is room. The selected one is set first and always whole; another that
  // finds no room is shortened to its value, then left to the list
  function m3dvalPlates(taken, lead) {
    var ov = V3.ov, w = V3.sizeW, h = V3.sizeH, out = '', T = window.THREE, soft = ov.boxes.map(function (b) {
      var a = m3dProj(b.pts[0]), c = m3dProj(b.pts[1]); return {id: b.id, x0: Math.min(a.x, c.x) - 5, x1: Math.max(a.x, c.x) + 5, y0: Math.min(a.y, c.y) - 5, y1: Math.max(a.y, c.y) + 5};
    }), g = m3dProj(new T.Vector3(0, 0, V3.dims.L / 2)), gap = {x0: g.x - 24, x1: g.x + 24, y0: g.y - 16, y1: g.y + 16};
    ov.vals.slice().sort(function (a, b) { return (b.sel ? 1 : 0) - (a.sel ? 1 : 0); }).forEach(function (v) {
      var q = m3dProj(v.p), best = null;
      if (!(q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h)) { return; }
      [v.text, v.short].forEach(function (text, k) {
        if (best) { return; }
        var tw = 20 + 6.9 * text.length;
        for (var r = 26; r <= 170; r += 18) {
          for (var j = 0; j < 12; j++) {
            var a = j * Math.PI / 6, cx = q.x + Math.cos(a) * (r + tw / 2 * Math.abs(Math.cos(a))), cy = q.y + Math.sin(a) * r, b = {x0: cx - tw / 2, y0: cy - 10, x1: cx + tw / 2, y1: cy + 10}, c = r + (Math.sin(a) > 0.1 ? 6 : 0);
            if (b.x0 < 4 || b.y0 < 4 || b.x1 > w - 4 || b.y1 > h - 4 || taken.some(function (o) { return m3dOver(b, o, 3) > 0; })) { continue; }
            soft.forEach(function (o) { c += m3dOver(b, o, 0) > 0 ? (o.id === v.id ? 80 : 30) + m3dOver(b, o, 0) * 0.12 : 0; }); c += m3dOver(b, gap, 0) * 0.3;
            if (!best || c < best.c) { best = {c: c, r: b, text: text, w: tw}; }
          }
        }
        if (best && !k && !v.sel && best.r && best.c > 190) { best = null; }
      });
      if (!best) { return; }
      taken.push(best.r); lead(q.x, q.y, best.r, v.sel ? 'on' : 'b');
      out += '<span class="m3dval-tag' + (v.sel ? ' on' : '') + (v.faint ? ' faint' : '') + '" data-m3dval-tag="' + v.id + '" style="left:' + best.r.x0.toFixed(1) + 'px;top:' + best.r.y0.toFixed(1) + 'px;width:' + best.w.toFixed(1) + 'px">' + esc(best.text) + '</span>';
    });
    return out;
  }

  // ------------------------------------------------------------------ choosing a value
  function m3dvalPick(id) {
    var sum = S.summary, d = m3dvData(sum, 'values'), v = m3dvalOf(d, id);
    if (m3dvOn(sum) !== 'values' || !v) { return; }
    m3dvalStop();
    V3.val = V3.val === id ? '' : id;
    if (V3.mode === 'setup') { V3.side = 'pass'; V3.sel = null; m3dsPaint(); } else { m3dvCausePaint(sum); }
    if (!V3.touched) { var go = V3.val ? m3dvalView(V3.val) : sum.fault_kind ? 'whole' : 'values'; if (V3.view !== go) { m3dView(go, true); m3dDraw(); } }
    var side = V3.slot.querySelector('#m3d-side'), li = V3.val && side.querySelector('.m3dval-list li.on');
    if (li) { var a = li.getBoundingClientRect(), b = side.getBoundingClientRect(); if (a.top < b.top || a.bottom > b.bottom) { side.scrollTop += a.top - b.top - 8; } }
    announce(V3.val ? m3dvalRow(id).name + ': ' + m3dvalWords(v) + '.' : 'Nothing selected.');
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && V3.on && V3.slot && e.target.closest('[data-m3dval],[data-m3dval-tag],[data-m3dval-route]');
    if (!t || !V3.slot.contains(t)) { return; }
    if (t.hasAttribute('data-m3dval-route')) { m3dvalRoute(); return; }
    m3dvalPick(t.getAttribute('data-m3dval') || t.getAttribute('data-m3dval-tag'));
  });

  // ------------------------------------------------------------------ the passes one after the other
  // a button beside the passes while the values are shown; under reduced motion it goes one pass on
  function m3dvalRouteButton() {
    var w = m3dWords(), go = V3.route && !m3dReduce();
    return m3dvOn(S.summary) === 'values' && S.summary.setup_view.passes.length > 1 ? '<button type="button" class="m3d-pl" data-m3dval-route="1">' + esc(m3dReduce() ? w.route_next : go ? w.route_stop : w.route_play) + '</button>' : '';
  }
  function m3dvalStop() { if (V3.route) { clearTimeout(V3.route); V3.route = 0; if (V3.slot) { V3.slot.setAttribute('data-m3d-route', 'no'); } } }
  function m3dvalNext(first) {
    var ps = S.summary.setup_view.passes, i = ps.map(function (p) { return p.label; }).indexOf(m3dsPass().label), n = first ? 0 : (i + 1) % ps.length;
    m3dsToPass(ps[n].label);
    return n;
  }
  function m3dvalSay() { var p = m3dsPass(), v = p.mill_values && m3dvalOf(p.mill_values, V3.val || 'roll_force'); announce('Pass ' + m3dsName(p) + (v ? ': ' + m3dvalRow(v.id).name + ' ' + m3dvalWords(v) : '') + '.'); }
  function m3dvalRoute() {
    if (V3.route) { m3dvalStop(); m3dsPaint(); return; }
    if (m3dReduce()) { m3dvalNext(false); m3dvalSay(); return; }
    var step = function () {
      if (!m3dsLive() || m3dvOn(S.summary) !== 'values' || document.hidden) { m3dvalStop(); return; }
      if (m3dvalNext(false) < S.summary.setup_view.passes.length - 1) { V3.route = setTimeout(step, M3DVAL_STEP); return; }
      m3dvalStop(); m3dsPaint(); m3dvalSay();
    };
    V3.route = setTimeout(step, M3DVAL_STEP); V3.slot.setAttribute('data-m3d-route', 'yes');
    m3dvalNext(true); m3dsPaint(); announce('The passes are shown one after the other.');
  }
  // anything the person does ends it
  ['pointerdown', 'keydown'].forEach(function (n) {
    document.addEventListener(n, function (e) { if (V3.route && !(e.target.closest && e.target.closest('[data-m3dval-route]'))) { m3dvalStop(); if (m3dsLive()) { m3dsPut('bar', m3dsBar()); } } }, true);
  });
  // ------------------------------------------------------------------ render and navigation
  function render() {
    var active = document.activeElement && document.activeElement.id;
    var y = window.scrollY;
    if (S.view === 'front') { renderFront(); return; }
    if (S.view === 'input') { renderInput(); S.drawnKey = drawnState(); }
    renderDrawer(); positionNote();
    if (active) { var a = document.getElementById(active); if (a) { a.focus({preventScroll: true}); } }
    restoreFocus();
    markBusy();
    window.scrollTo(0, y);
  }
  function goStep(step, qid) {
    S.view = 'input'; S.step = step;
    stopPoll(); resumeCheck();
    renderInput(); renderDrawer(); S.drawnKey = drawnState();
    histSet({screen: 'step', way: way(), step: S.step}); schedulePersist(); positionNote();
    if (qid) {
      var node = document.getElementById('f-q-' + qid);
      if (node) {
        for (var det = node.closest('details'); det; det = det.parentElement && det.parentElement.closest('details')) { det.open = true; }
        node.scrollIntoView({block: 'center'}); node.classList.add('flash');
        var inp = node.querySelector('input,select,button'); if (inp) { inp.focus({preventScroll: true}); }
      }
    } else { window.scrollTo(0, 0); }
  }

  // leaving the current view: replies that would change the view or the result are dropped
  function stopPoll() { S.nav += 1; if (S.poll) { clearTimeout(S.poll); S.poll = null; } if (CONN.down) { setTimeout(paintConn, 0); } }
  function openRun(id, opts) {
    stopPoll(); S.starting = false;
    S.drawer = false; renderDrawer();
    S.openChecks = {}; S.pending = {}; S.compare = opts && opts.keepCompare ? S.compare : null; S.whatif = null; S.openCause = null; S.notesOpen = false;
    S.view = 'run'; holdCheck();
    histSet({screen: 'run', id: id}); positionNote();
    poll(id, true);
  }
  function poll(id, first, tries) {
    var nav = S.nav;
    api('GET', '/api/runs/' + id).then(function (r) {
      if (nav !== S.nav) { return; }                      // another run or view opened since
      // SPEC28 4.1: no answer (the app stopped, or the time limit passed): the view stays, says
      // so and asks again (1, 2, 4, 8, then every 15 s, and at once when the app answers)
      if (r.status === 0) {
        pollTrouble(id);
        var again = function () { if (nav === S.nav && S.poll) { clearTimeout(S.poll); S.poll = null; poll(id, first, (tries || 0) + 1); } };
        S.poll = setTimeout(again, retryDelay(tries || 0));
        whenBack('poll', again);
        return;
      }
      // SPEC28 4.7: a run that is not in the runs folder (deleted here or in another window)
      if (r.status === 404) { S.poll = null; renderGone(false); return; }
      if (r.status !== 200) { var et = (r.data.error || {}).text || 'This run cannot be opened.'; app.innerHTML = '<div class="wrap"><div class="card errorbox" role="alert"><p>' + esc(et) + '</p>' + logButton(et) + '<button type="button" class="btn" data-back-input="1">Back to the answers</button></div></div>'; return; }
      var st = r.data, run = st.run;
      pollTrouble(null);
      S.run = run;
      watchUpdate(run);
      if (run.status === 'queued' || run.status === 'running') {
        if (first || !document.getElementById('elapsed')) { renderRunning(st); }
        else { updateRunning(st); }
        S.poll = setTimeout(function () { poll(id, false); }, 700);
        return;
      }
      S.poll = null;
      var fromWaiting = !!document.getElementById('elapsed');
      if (S.doneRun && S.doneRun.id === run.id && !document.hidden) { clearDone(); }
      if (run.status === 'done' && run.summary_error) { renderSummaryError(st); return; }
      // SPEC28 package 3: a summary this page cannot read is not drawn (its report and files are)
      if (run.status === 'done' && !summaryReadable(st.summary)) { renderUnreadable(st); return; }
      if (run.status !== 'done') {
        api('GET', '/api/runs/' + id + '/answers.json').then(function (a) { if (nav !== S.nav) { return; } S.runAnswers = a.status === 200 ? a.data.answers : null; renderFailed(st); }).catch(pageFailed);
        return;
      }
      Promise.all([api('GET', '/api/runs/' + id + '/answers.json'),
        run.base_run_id && !run.base_deleted ? api('GET', '/api/runs/' + run.base_run_id) : Promise.resolve(null)]).then(function (res) {
        if (nav !== S.nav) { return; }
        S.runAnswers = res[0].status === 200 ? res[0].data.answers : null;
        S.baseSummary = res[1] && res[1].status === 200 && summaryReadable(res[1].data.summary) ? res[1].data.summary : null;
        S.sensRuns = st.sensitivity_runs || [];
        if (st.summary && st.summary.way_in === 'setup' && S.wayIn !== 'setup') { S.wayIn = 'setup'; }
        renderResult(st);
        // after "Update the result" the result opens at the shortlist, its change line on top
        if (S.afterUpdate === run.id && document.getElementById('shortlist')) { S.afterUpdate = null; window.scrollTo(0, 0); jumpTo('shortlist'); }
        // package 3 (finding 4): a finished second step opens at "What moves the closest limits"
        else if ((first || fromWaiting) && run.kind === 'sensitivity' && document.getElementById('setup-moves')) { window.scrollTo(0, 0); jumpTo('setup-moves'); }
        else if (first || fromWaiting) { window.scrollTo(0, 0); var hd = app.querySelector('.headline .text, .setup-top h2'); if (hd) { hd.setAttribute('tabindex', '-1'); hd.focus({preventScroll: true}); } }
      }).catch(pageFailed);
    }).catch(pageFailed);
  }
  // SPEC28 4.1: the line of the waiting view while the app does not answer (null: answered). A
  // run opened while the app does not answer gets a waiting card of its own
  function pollTrouble(id) {
    var line = document.getElementById('run-conn');
    if (id === null) { if (line && !line.hidden) { line.hidden = true; line.textContent = ''; paintConn(); } return; }
    if (!line && !document.getElementById('elapsed')) {
      app.innerHTML = '<div class="wrap"><section class="card running"><div class="runhead"><div class="spinner" aria-hidden="true"></div><div>' +
        '<h2 id="run-title">Opening the run</h2></div></div><p class="connline" id="run-conn" role="status" hidden></p>' +
        '<div class="takeaway"><button type="button" class="btn" data-back-input="1">Back to the answers</button></div></section></div>';
      line = document.getElementById('run-conn');
    }
    if (line && line.hidden) { line.hidden = false; line.innerHTML = '<strong>' + CONN_LINE + '</strong> <span class="small">' + CONN_HINT + '</span>'; }
    paintConn();                                  // the line says it here: the bar is not shown
  }
  var CONN_LINE = 'The app does not answer. Trying again…', CONN_HINT = 'If you closed the app, start it again.';
  // SPEC28 4.7: the run shown is no longer in the runs folder: deleted here (true) or elsewhere
  function renderGone(here) {
    stopPoll(); S.run = null; S.summary = null; S.compare = null;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2 tabindex="-1" id="gone-h">' + (here ? 'The run was deleted' : 'This run is no longer here') + '</h2>' +
      '<p>' + (here ? 'Its folder was removed from this computer.' : 'It was deleted, perhaps in another window.') + '</p>' +
      '<div class="takeaway"><button type="button" class="btn primary" data-new="1">New screening</button><button type="button" class="btn" data-drawer="1">Previous runs</button></div></section></div>';
    var h = document.getElementById('gone-h'); if (h && here && !S.drawer) { h.focus({preventScroll: true}); }
  }
  // an action on the run shown was refused with 404: if the run itself is gone, say so;
  // otherwise the action's own message
  function goneOr(id, otherwise) {
    api('GET', '/api/runs/' + id).then(function (s) { if (s.status === 404) { renderGone(false); } else { otherwise(); } }).catch(pageFailed);
  }
  // a chip of the result bar: the card's heading lands below the bar (its scroll margin) and
  // takes the focus
  function jumpTo(id) {
    var sec = document.getElementById(id);
    // issue 88: the computed blocks are not drawn while the table shows one kind of row only
    if (!sec && (id === 'break-indicators' || id === 'output-energy')) { sec = document.getElementById('setup-table'); announce('Show every kind of row in the table to see this part.'); }
    if (!sec) { return; }
    var fold = sec.querySelector('details[data-jumpopen]');
    // issue 88: the full list of checks; kept open when the result is drawn again (a resize)
    if (fold) { fold.open = true; if (fold.dataset.more) { S.openMore = S.openMore || {}; S.openMore[fold.dataset.more] = true; } }
    sec.scrollIntoView({block: 'start'});
    focusHead(headOf(sec));
  }
  function headOf(sec) { return sec.matches('h2, summary') ? sec : sec.querySelector('h2, :scope > summary') || sec; }
  function focusHead(hd) {
    if (hd.tagName !== 'SUMMARY' && !hd.hasAttribute('tabindex')) { hd.setAttribute('tabindex', '-1'); }
    hd.focus({preventScroll: true});
  }
  // what has the focus and no id of its own: the heading a chip jumped to, or the title of a fold
  // whose state is kept. Returns how to find it again once the result is drawn anew
  function focusPlace() {
    var a = document.activeElement;
    if (!a || a === document.body || a.id || !app.contains(a)) { return null; }
    var fold = a.tagName === 'SUMMARY' && a.parentNode.dataset.more, sec = a.closest('[id]');
    if (fold) { return function () { return app.querySelector('details[data-more="' + fold + '"] > summary'); }; }
    if (sec && sec !== app && headOf(sec) === a) { var id = sec.id; return function () { var s = document.getElementById(id); return s && headOf(s); }; }
    return null;
  }
  function rerenderResult() {
    var y = window.scrollY, active = document.activeElement && document.activeElement.id;
    var key = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('data-cause');
    var place = focusPlace(), at = place && document.activeElement.getBoundingClientRect().top;
    renderResult({run: S.run, summary: S.summary});
    if (active && document.getElementById(active)) { document.getElementById(active).focus({preventScroll: true}); }
    else if (key) { var b = app.querySelector('[data-cause="' + key + '"]'); if (b) { b.focus({preventScroll: true}); } }
    window.scrollTo(0, y);
    // issue 88: a redraw (250 ms after a resize) must not take the focus from the heading a chip has
    // just jumped to, nor move it on the screen
    var hd = place && place();
    if (hd) { focusHead(hd); window.scrollBy(0, hd.getBoundingClientRect().top - at); }
  }

  // SPEC28 4.3: one click starts one run: the button is off from the click (before the inputs
  // settle) until the start is refused; the start carries an id the app starts once
  function runButton(on) { S.starting = !on; var btn = document.getElementById('runbtn'); if (btn) { btn.disabled = !on; } }
  function runMsg(text) { var m = document.getElementById('runmsg'); if (m) { m.textContent = text || ''; m.classList.toggle('err', !!text); } }
  function startRun() {
    if (S.starting) { return; }
    runButton(false);
    // first let pending edits and checks settle, so the run starts from what is drawn
    settle().then(startRunNow).catch(pageFailed);
  }
  function startRunNow() {
    S.runTried = true;       // from now on an empty product is marked as any other answer
    if (S.generalError || Object.keys(S.errors).length) {
      runButton(true);
      var first = Object.keys(S.errors)[0];
      if (first && Q[first]) { goStep(stepOf(first), first); }
      markErrors(); updateSide();
      return;
    }
    var b = body(), rev = S.rev, nav = S.nav; b.profile = S.profile;
    if (isSetup() && setupViewQ()) { b.display = {setup_view: setupViewNow()}; }     // SPEC28 package 9: beside the answers, never in them
    runButton(false);
    startCall('/api/runs', b, nav, function (waiting) { runMsg(waiting ? CONN_LINE : ''); }).then(function (r) {
      // the run is what was pressed; it is opened unless the person went elsewhere meanwhile
      if (r.status === 202) { answersRan(rev); if (nav === S.nav) { openRun(r.data.id); } else { runButton(true); } return; }
      runButton(true);
      if (r.status === 0) { return; }                    // the person went elsewhere meanwhile
      if (!accept(rev)) { runCheck().catch(pageFailed); return; }          // refused for inputs no longer held
      var e = r.data.error || {text: 'The run could not be started.'};
      var patched = applyReconciled(r.data);
      if (patched) { touch(); }
      if (patched || (r.data.reconciled || []).length) {
        // a run is never started from answers the person has not seen: show the redrawn header
        S.check = null; runCheck().catch(pageFailed);
        goStep(Q[e.question] ? stepOf(e.question) : S.step, e.question);
        return;
      }
      if (e.question) { S.errors[e.question] = e.text; goStep(Q[e.question] ? stepOf(e.question) : S.step, e.question); markErrors(); }
      else { S.generalError = e.text; updateSide(); }
    }).catch(pageFailed);
  }

  function setPreset(id, info) {
    var keepSteps = ['see', 'rolling'];
    S.bannerBack = null; S.bannerSpot = null; S.sheetNote = null;
    touch(); S.ctx += 1;
    S.presetId = id;
    var p = preset();
    var keepVals = {}, keepOr = {};
    if (p.kind === 'mill') {
      // pull request 12 review: an answer left at the old mill's typical value ("preset") takes
      // the new mill's typical value; only the person's own values are kept
      Object.keys(S.touched).forEach(function (k) { if (Q[k] && keepSteps.indexOf(stepOf(k)) >= 0 && !(Q[k].origin_tracked && (S.answers.origins[k] || 'preset') === 'preset')) { keepVals[k] = S.answers.values[k]; keepOr[k] = S.answers.origins[k]; } });
    }
    S.answers.values = clone(p.answers.values);
    S.answers.origins = clone(p.answers.origins);
    S.answers.own_mill = !!p.answers.own_mill;
    if (p.kind !== 'mill') { S.touched = {}; S.answers.name = p.kind === 'example' ? p.label : (p.answers.name || ''); } else {
      Object.keys(keepVals).forEach(function (k) { S.answers.values[k] = keepVals[k]; if (keepOr[k]) { S.answers.origins[k] = keepOr[k]; } });
      var t = {}; Object.keys(keepVals).forEach(function (k) { t[k] = true; }); S.touched = t;
    }
    var dep = {}; Object.keys(S.dependent || {}).forEach(function (k) { if (S.touched[k]) { dep[k] = true; } }); S.dependent = dep;
    if (S.provBack) { S.provBack = {}; }
    S.suggested = {}; S.check = null; S.errors = {}; S.generalError = null; S.productInfo = null; S.runTried = false;
    S.model = null; S.modelKey = null; S.modelStale = false; S.notices = {};
    S.banner = p.kind === 'example' && p.way_in === 'setup' ? 'Loaded "' + p.label + '". Its mill values are synthetic, not your mill.' :
      p.kind === 'example' ? 'Loaded "' + p.label + '". Its observations were generated by the model, not seen on a plant.' :
      p.kind === 'file' ? 'Opened the case file. Its values are shown as your answers.' : null;
    // a starting point that asks for the sensitivity run: never run unannounced (both ways)
    if (p.sensitivity_asked) {
      S.banner = (S.banner ? S.banner + ' ' : '') + (isSetup() ? 'It asks for the sensitivity run ("what moves it"): it is not run with the table; the result offers it as its own step.' :
        'It asks for the sensitivity run of a set-up check ("what moves it"): it is not run here; it is offered on the set-up path ("Check a set-up"), on the result.');
    }
    // SPEC25 package 9: a starting point that asks for "Along the coil" (decision: run with the table)
    if (p.along_coil_asked && p.kind !== 'example') {
      S.banner = (S.banner ? S.banner + ' ' : '') + (isSetup() ? 'It asks for "Along the coil": that is computed with the table and shown on the result (see the line beside the run button).' :
        'It asks for "Along the coil" of a set-up check: it is not computed here; it is offered on the set-up path ("Check a set-up").');
    }
    scheduleCheck();
  }

  function cycleNozzle(i) {
    // the server applies the rule; the drawing shows the state it then reports
    sendEdit({op: 'cycle', index: i}, '[data-noz="' + i + '"]', function () {
      var h = model().header, n = h && h.nozzles[i];
      if (n) { announce('Nozzle ' + n.number + ': ' + n.state); }
    });
  }
  var live = null;
  function announce(t) {
    if (!live) { live = document.createElement('div'); live.className = 'sr'; live.setAttribute('aria-live', 'polite'); document.body.appendChild(live); }
    live.textContent = t;
  }

  // a typed band position outside the strip is refused at the field with a plain message (it
  // was moved to the edge without a word); clicks, drags and arrow keys stay on the strip
  function bandInRange(mm, node) {
    var wmm = Math.round(model().strip.width_m * 1000);
    var bad = !(mm >= 0 && mm <= wmm);
    S.bandErr = bad ? mm.toLocaleString('en-GB') + ' mm is not on the strip: it is ' + wmm.toLocaleString('en-GB') +
      ' mm wide. Enter a position from 0 to ' + wmm.toLocaleString('en-GB') + ' mm from the strip edge.' : null;
    var box = document.getElementById('bp-err');
    if (box) { box.textContent = S.bandErr || ''; }
    if (node) { node.setAttribute('aria-invalid', bad ? 'true' : 'false'); }
    return !bad;
  }
  function setBands(list, focusIndex) {
    var wmm = Math.round(model().strip.width_m * 1000);
    list = list.map(function (x) { return Math.max(0, Math.min(wmm, Math.round(x))); });
    setVal('band_positions', list.length ? list : null);
    // drawn when the server's model of the new case arrives (redrawn on any difference)
    S.focusSel = focusIndex !== undefined ? '[data-band="' + focusIndex + '"]' : null;
    checkNow().catch(pageFailed);
  }
  // edits compose on the stored answer (what was typed); what is drawn is the model
  function bandsList() { var v = val('band_positions'); return Array.isArray(v) ? v.slice() : []; }
  function svgMm(svg, evt) {
    var pt = svg.createSVGPoint(); pt.x = evt.clientX; pt.y = evt.clientY;
    var p = pt.matrixTransform(svg.getScreenCTM().inverse());
    var ml = Number(svg.getAttribute('data-ml')), sx = Number(svg.getAttribute('data-sx')), edge = Number(svg.getAttribute('data-edge'));
    return ((p.x - ml) / sx - edge) * 1000;
  }

  // pending changes (check-and-update loop) or form answers
  function ctxOf(node) { return node.closest('.inline-q') ? 'p' : 'f'; }
  function store(id, v, node) {
    if (ctxOf(node) === 'p') { S.pending[id] = v; rerenderResult(); return; }
    setVal(id, v);
  }

  // ------------------------------------------------------------------ events
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-way],[data-way-kind],[data-front],[data-pass],[data-sens],[data-step],[data-run],[data-cause],[data-answer],[data-check],[data-update],[data-discard],[data-open-run],[data-rerun],[data-cancel],[data-back-input],[data-goto],[data-report],[data-download],[data-print],[data-drawer],[data-trywhatif],[data-wstep],[data-list-add],[data-list-del],[data-route-use],[data-band-add],[data-band-del],[data-band-clear],[data-noz],[data-noz-reset],[data-noz-init],[data-defaults],[data-new],[data-mark],[data-clear-group],[data-open-section],[data-est-row],[data-est-all],[data-jump],[data-example],[data-prov],[data-prov-reset],[data-reload],[data-runs-retry],[data-del-ask],[data-del-keep],[data-del-yes],[data-quit],[data-open-folder],[data-sheet-get],[data-sheet-fill],[data-sheet-note-close]');
    if (!t) { var m = e.target.closest('.mark'); if (m) { showTip(m); } return; }
    var d = t.dataset;
    if (d.way) { chooseWay(d.way); }
    else if (d.wayKind) { chooseKind(d.wayKind); }
    else if (d.front) { stopPoll(); renderFront(); }
    else if (d.pass) {
      pickPassTab(d.pass); rerenderResult();
      if (d.gotoTable) { var tb = document.getElementById('setup-table'); if (tb) { tb.scrollIntoView({block: 'start'}); } }
      var tab = app.querySelector('.ptab[data-pass="' + d.pass.replace(/"/g, '\\"') + '"]'); if (tab && !d.gotoTable) { tab.focus({preventScroll: true}); }
    }
    else if (d.sens) {
      var navS = S.nav; t.disabled = true;
      startCall('/api/runs/' + d.sens + '/sensitivity', {}, navS).then(function (r) { if (navS !== S.nav) { return; } if (r.status === 202) { openRun(r.data.id); } else if (r.status === 404) { goneOr(d.sens, function () { t.disabled = false; alertBox((r.data.error || {}).text); }); } else { t.disabled = false; alertBox((r.data.error || {}).text); } }).catch(pageFailed);
    }
    else if (d.step) { goStep(d.step); }
    else if (d.run) { startRun(); }
    else if (d.cause) { S.openCause = S.openCause === d.cause ? null : d.cause; rerenderResult(); var dd = document.getElementById('detail-' + d.cause); if (dd) { dd.scrollIntoView({block: 'nearest'}); } }
    else if (d.answer) { var k = 'nl-' + S.openCause + '-' + d.answer; S.openChecks[k] = !S.openChecks[k]; rerenderResult(); }
    else if (d.check) { S.openChecks[d.check] = !S.openChecks[d.check]; rerenderResult(); }
    else if (d.update) {
      var navU = S.nav, upId = S.run.id; t.disabled = true;
      startCall('/api/runs/' + upId + '/variant', {changes: S.pending, profile: S.run.profile, kind: 'update', label: String(S.run.stored_name || S.run.name || '').replace(/ \((updated|what-if)\)$/, '') + ' (updated)'}, navU).then(function (r) {
        if (navU !== S.nav) { return; }
        t.disabled = false;
        if (r.status === 202) { S.afterUpdate = r.data.id; openRun(r.data.id); } else if (r.status === 404) { goneOr(upId, function () { alertBox((r.data.error || {}).text || 'The update could not be started.'); }); } else { alertBox((r.data.error || {}).text || 'The update could not be started.'); }
      }).catch(pageFailed);
    }
    else if (d.discard) { S.pending = {}; S.openChecks = {}; rerenderResult(); }
    else if (d.openRun) { openRun(d.openRun); }
    else if (d.rerun) { var navR = S.nav; t.disabled = true; startCall('/api/runs/' + d.rerun + '/rerun', {profile: d.profile || 'detailed'}, navR).then(function (r) { if (navR !== S.nav) { return; } t.disabled = false; if (r.status === 202) { openRun(r.data.id); } else if (r.status === 404) { goneOr(d.rerun, function () { alertBox((r.data.error || {}).text); }); } else { alertBox((r.data.error || {}).text); } }).catch(pageFailed); }
    else if (d.cancel) { var navC = S.nav; api('POST', '/api/runs/' + d.cancel + '/cancel', {}).then(function () { if (navC === S.nav) { stopPoll(); poll(d.cancel, true); } }).catch(pageFailed); }
    else if (d.backInput) { if (S.run && S.view !== 'input') { reopenRun(S.run.id, null); } else { goStep(S.step); } }
    else if (d.sheetGet) { openSheetGet(t); }                 // SPEC28 package 7b
    else if (d.sheetFill) { pickSheetFile(); }
    else if (d.sheetNoteClose) { S.sheetNote = null; var sn = document.getElementById('sheetnote'); if (sn) { sn.remove(); } var sl = app.querySelector('[data-sheet-fill]'); if (sl) { sl.focus({preventScroll: true}); } }
    else if (d.goto) { if (S.view !== 'input' && S.run) { reopenRun(S.run.id, d.goto); } else { goStep(stepOf(d.goto), d.goto); } }
    else if (d.report) { apiBlob('/api/runs/' + d.report + '/report.html').then(function (b) { window.open(URL.createObjectURL(new Blob([b], {type: 'text/html'})), '_blank', 'noopener'); }, function () { goneOr(d.report, function () { alertBox('The report is not available.'); }); }).catch(pageFailed); }
    else if (d.download) {
      var dlRun = S.run;
      apiBlob('/api/runs/' + dlRun.id + '/' + d.download).then(function (b) {
        var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = (dlRun.name || 'band').replace(/[^A-Za-z0-9_.-]+/g, '-') + '.' + d.download;
        document.body.appendChild(a); a.click(); a.remove();
      }, function () { goneOr(dlRun.id, function () { /* the file is not there: nothing to save */ }); }).catch(pageFailed);
    }
    else if (d.print) { printOnePage(d.print); }
    else if (d.drawer !== undefined) {
      if (d.drawer === '1') { S.drawer = true; refreshRuns(); } else { closeDrawer(); }
    }
    else if (d.trywhatif) { tryWhatIf(); }
    else if (d.quit) { quitApp(t); }
    else if (d.openFolder) { openFolder(d.openFolder, t); }
    else if (d.wstep) {
      var inp = document.getElementById('wi-' + d.wstep); var v = Number(inp.value) + Number(d.d);
      inp.value = Math.round(v * 1000) / 1000; S.whatif = S.whatif || {}; S.whatif[d.wstep] = Number(inp.value);
    }
    else if (d.listAdd) {
      var q = Q[d.listAdd], cur = (ctxOf(t) === 'p' ? PEND : FORM).get(q.id);
      var rows = Array.isArray(cur) ? clone(cur) : [], row = {};
      q.fields.forEach(function (f) { row[f.name] = f.kind === 'choice' && !f.optional ? f.choices[0].value : f.kind === 'numbers' ? [] : null; });
      rows.push(row); store(q.id, rows, t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.listDel) {
      var q2 = Q[d.listDel], rows2 = clone((ctxOf(t) === 'p' ? PEND : FORM).get(q2.id) || []);
      rows2.splice(Number(d.row), 1); store(q2.id, rows2.length ? rows2 : null, t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.routeUse) {
      var r0 = (val('route') || [])[Number(d.routeUse)];
      if (r0) {
        [['entry_gauge', 'entry_thickness_m'], ['exit_gauge', 'exit_thickness_m'], ['flow_stress', 'mean_flow_stress_pa'], ['friction', 'friction_coefficient'],
          ['entry_tension', 'entry_tension_pa'], ['exit_tension', 'exit_tension_pa'], ['exit_speed', 'exit_speed_m_s']].forEach(function (p) {
          // an estimated flow stress stays estimated on the pass (never the person's own value)
          if (isNum(r0[p[1]])) { setVal(p[0], r0[p[1]], p[0] === 'flow_stress' && r0.mean_flow_stress_estimated ? {origin: 'estimated', fromEstimate: true} : undefined); }
        });
        if (r0.mean_flow_stress_estimated && isNum(r0.mean_flow_stress_pa)) { S.answers.pass_flow_stress_estimated = true; }
        // SPEC26 3.2: a pass on a logged force with no friction: the friction is left at the
        // typical value, so the pass takes the row's force and its friction is backed out of it
        if (isNum(r0.measured_roll_force_n) && !isNum(r0.friction_coefficient)) {
          S.answers.values.friction = clone(pv('friction')); S.answers.origins.friction = 'preset'; S.touched.friction = true; touch();
        }
        render(); checkNow().catch(pageFailed);
      }
    }
    else if (d.estRow !== undefined || d.estAll) {
      // SPEC26 A3 (d): the estimated figure, recorded as estimated, on one row or on every row
      // without a flow stress
      var est = routeEstimate(), rs = clone(val('route') || []);
      if (est) {
        rs.forEach(function (row, i) {
          if ((d.estAll && !isNum(row.mean_flow_stress_pa)) || String(i) === d.estRow) { row.mean_flow_stress_pa = est.value_mpa; row.mean_flow_stress_estimated = true; }
        });
        setVal('route', rs); render(); checkNow().catch(pageFailed);
      }
    }
    else if (d.bandAdd) { var nb = document.getElementById('bp-new'), nv = Number(nb.value); if (nb.value !== '' && isFinite(nv) && bandInRange(nv, nb)) { nb.value = ''; setBands(bandsList().concat([nv]), bandsList().length); } }
    else if (d.bandDel !== undefined) { var bl = bandsList().slice(); bl.splice(Number(d.bandDel), 1); setBands(bl); }
    else if (d.bandClear) { setBands([]); }
    else if (d.noz !== undefined && !t.closest('svg').dataset.dragging) { cycleNozzle(Number(d.noz)); }
    else if (d.nozReset) { sendEdit({op: 'clear'}); }
    else if (d.nozInit) { sendEdit({op: 'all_healthy'}); }
    else if (d.defaults) { productDefaults(); }
    else if (d.clearGroup) { clearGroup(d.clearGroup); }
    else if (d.openSection) {
      e.preventDefault();
      var sec = document.getElementById('sec-' + d.openSection);
      if (sec) { sec.open = true; sec.scrollIntoView({block: 'start'}); sec.querySelector('summary').focus({preventScroll: true}); }
    }
    else if (d.new) { newScreening(t); }
    else if (d.example) { loadExample(d.example, t); }
    else if (d.prov) { toggleProv(d.prov); }
    else if (d.provReset) { resetProv(d.provReset); }
    else if (d.jump) { e.preventDefault(); jumpTo(d.jump); }
    else if (d.reload) { window.location.reload(); }
    else if (d.runsRetry) { refreshRuns(); }
    else if (d.delAsk) { askDelete(d.delAsk, t); }
    else if (d.delKeep) { keepRun(); }
    else if (d.delYes) { deleteRun(d.delYes, t); }
  });

  // package 4 (finding 6): the origin control. One press marks the value "measured"; the next
  // press gives back what it was ("typical" when the value is the starting point's, else
  // "estimated"); "Use the typical value" sets the value and its origin back
  function toggleProv(id) {
    if (!Q[id]) { return; }
    var o = provOf(id), n;
    S.provBack = S.provBack || {};
    if (o === 'measured') { n = S.provBack[id] && S.provBack[id] !== 'measured' ? S.provBack[id] : (same(val(id), pv(id)) ? 'preset' : 'estimated'); }
    else { S.provBack[id] = o; n = 'measured'; }
    // pull request 12 review: never "typical" on a value that is not the typical one
    n = originFor(id, n);
    S.answers.origins[id] = n; S.touched[id] = true;
    if (n !== 'preset') { onlyOne(id); }
    touch(); paintProv(id); scheduleCheck();
    announce('Where this value comes from: ' + PROV_WORD[n]);
  }
  function resetProv(id) {
    if (!Q[id]) { return; }
    if (id === 'flow_stress') { delete S.answers.pass_flow_stress_estimated; }
    S.answers.values[id] = clone(pv(id)); S.answers.origins[id] = 'preset'; S.touched[id] = true;
    if (S.provBack) { delete S.provBack[id]; }
    touch(); scheduleCheck();
    S.focusSel = '[data-prov="' + id + '"]'; render();
    announce(qWord(Q[id]) + ': back to the typical value');
  }
  // issue 88: the one-page summary is the first page of the run's report, printed alone; what the
  // browser's own print command prints stays the whole page. A report without that page (made by
  // an earlier version, or not made) prints the page as it is.
  function printOnePage(id) {
    apiBlob('/api/runs/' + id + '/report.html').then(function (b) { return b.text(); }).catch(function () { return ''; }).then(function (t) {
      var doc = new DOMParser().parseFromString(t, 'text/html'), page = doc.querySelector('.repfront'), css = doc.getElementById('front-css');
      onePageGone();
      if (page && css) {
        var box = document.createElement('div');
        box.id = 'onepage'; box.className = 'onepage';
        [css, doc.querySelector('h1'), page].forEach(function (n) { box.appendChild(document.importNode(n, true)); });
        document.body.appendChild(box); document.body.classList.add('print-one');
      }
      window.print();
    }).catch(pageFailed);
  }
  function onePageGone() { var x = document.getElementById('onepage'); if (x) { x.remove(); } document.body.classList.remove('print-one'); }
  function alertBox(t) { announce(t || ''); window.alert(t || 'Something went wrong.'); }

  function reopenRun(runId, gotoQ) {
    // "Change the answers": the server gives the run's own starting point (a named one, or the
    // run's stored case) and answers that rebuild exactly that run's case
    var nav = S.nav, rev = S.rev;
    api('GET', '/api/runs/' + runId + '/reopen').then(function (r) {
      if (nav !== S.nav || rev !== S.rev) { return; }      // the person moved on meanwhile
      if (r.status === 404) { goneOr(runId, function () { alertBox((r.data.error || {}).text || 'This run cannot be reopened.'); }); return; }
      if (r.status !== 200) { alertBox((r.data.error || {}).text || 'This run cannot be reopened.'); return; }
      touch(); S.ctx += 1;
      var ro = r.data, a = ro.answers || {};
      S.presetsExtra = S.presetsExtra.filter(function (p) { return p.kind !== 'run'; });
      if (ro.preset_info) {
        var info = ro.preset_info; info.id = 'run_' + runId; info.ref = ro.preset;
        S.presetsExtra.push(info); S.presetId = info.id;
      } else { S.presetId = ro.preset; }
      S.answers = clone({values: a.values || {}, origins: a.origins || {}, own_mill: !!a.own_mill, name: a.name || ''});
      // SPEC24 package 10: a run reopens on its own way in (an older run: the cause-finding path)
      S.wayIn = ro.way_in || a.way_in || 'causes';
      S.touched = {}; Object.keys(S.answers.values).forEach(function (k) { S.touched[k] = true; });
      S.dependent = {}; S.provBack = {};
      // a question asked since that run (the mill modulus of the whole stand): the run used the
      // starting point's value, or what the housing stiffness of the run gives (said under it)
      if (S.answers.values.stretch_modulus === undefined) { S.answers.values.stretch_modulus = clone(pv('stretch_modulus')); S.answers.origins.stretch_modulus = 'preset'; }
      // pull request 12 review: a stored "preset" on a value other than the starting point's
      // (possible in runs made before this fix) shows the value that run computed with
      Object.keys(S.answers.values).forEach(function (k) {
        if (Q[k] && Q[k].origin_tracked && (S.answers.origins[k] || 'preset') === 'preset' && !same(val(k), pv(k))) { S.answers.values[k] = clone(pv(k)); }
      });
      S.suggested = {}; S.check = null; S.errors = {}; S.generalError = null;
      S.model = null; S.modelKey = null; S.modelStale = false; S.notices = {};
      if (ro.profile) { S.profile = ro.profile; }
      if (ro.display && ['pass', 'route', 'both'].indexOf(ro.display.setup_view) >= 0) { S.setupView = ro.display.setup_view; }   // SPEC28 package 9
      S.banner = 'These are the answers of the run "' + (ro.name || a.name || '') + '". Change what you need and run again.';
      S.bannerBack = {id: runId, text: S.banner};      // finding 10: the notice leads back to that result (or run)
      scheduleCheck();
      S.ranRev = S.rev;                 // issue 100: a run's own answers are not "not run yet"
      if (gotoQ) { goStep(stepOf(gotoQ), gotoQ); } else { goStep(stepIds()[0]); }
    }).catch(pageFailed);
  }

  function renderSummaryError(st) {
    var run = st.run;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2>The screening ran, but the visual summary could not be built</h2>' +
      '<p>' + esc(run.summary_error) + '</p><p class="screening-note">A screening result from a model that has not been compared with plant data, not a finding.</p>' +
      '<div class="takeaway">' + (run.report_available !== false ? '<button type="button" class="btn primary" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
      '<button type="button" class="btn" data-download="result.json">Download the result</button><button type="button" class="btn" data-download="case.json">Download the case file</button>' +
      logButton(run.summary_error) + '<button type="button" class="btn" data-back-input="1">Change the answers</button></div></section></div>';
  }

  // SPEC28 package 3 (L-APP-21): a stored run whose summary was made by another version of the
  // app (another schema name, or a revision above SUMMARY_READS): no result view, the report and
  // the files only
  function renderUnreadable(st) {
    var run = st.run;
    S.summary = null;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2>This result cannot be shown on this page</h2>' +
      '<p>This run was made by another version of the app. Its report and files are below.</p><p class="screening-note">A screening result from a model that has not been compared with plant data, not a finding.</p>' +
      '<div class="takeaway">' + (run.report_available !== false ? '<button type="button" class="btn primary" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
      '<button type="button" class="btn" data-download="result.json">Download the result</button><button type="button" class="btn" data-download="case.json">Download the case file</button></div></section></div>';
  }

  // issue 95: a tick of a question with several answers; the answer is the ticked values in the
  // listed order, null when nothing is ticked; "Nothing I know of" stands alone (ticking it
  // clears the others, ticking another clears it)
  var TICK_ALONE = 'nothing_known';
  function tickChanged(t, d) {
    var box = t.closest('fieldset');
    if (t.checked) {
      box.querySelectorAll('input[data-tick]').forEach(function (b) {
        if (b !== t && (d.v === TICK_ALONE || b.getAttribute('data-v') === TICK_ALONE)) { b.checked = false; }
      });
    }
    var v = Array.prototype.filter.call(box.querySelectorAll('input[data-tick]'), function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-v'); });
    store(d.tick, v.length ? v : null, t);
    if (ctxOf(t) === 'f') { S.focusSel = 'input[data-tick="' + d.tick + '"][data-v="' + d.v + '"]'; render(); }
  }

  document.addEventListener('change', function (e) {
    var t = e.target, d = t.dataset;
    if (d.tick) { tickChanged(t, d); }
    else if (d.chip) {
      var v = JSON.parse(d.v); if (d.chip === 'orientation' && ctxOf(t) === 'f') { S.touched.orientation = true; } store(d.chip, v, t);
      // the step is drawn again: focus goes back to the choice just made, not to the page start
      if (ctxOf(t) === 'f') { if (t.name) { S.focusSel = 'input[name="' + t.name + '"][data-v="' + (window.CSS && CSS.escape ? CSS.escape(d.v) : d.v) + '"]'; } render(); }
    }
    else if (d.select) {
      if (d.select === 'product' && Object.keys(S.suggested).length) {
        S.productInfo = 'You chose another product. The typical values filled in before were for the previous product: fill them in again for this one, or keep and check them.';
      }
      store(d.select, JSON.parse(t.value), t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.presetSelect) {
      var pv_ = t.value; t.value = S.presetId;       // shown as chosen once it is applied
      if (pv_ === '__file') { var cf = document.getElementById('casefile'); if (cf) { cf.click(); } }
      else { pickPreset(pv_, t); }
    }
    else if (d.profile) { S.profile = d.profile; updateSide(); }
    else if (d.text === 'temper' && ctxOf(t) === 'f') { refreshAfterMill(); }      // issue 95 rank 9
    else if (t.id === 'ownmill') { S.answers.own_mill = t.checked; touch(); scheduleCheck(); }
    else if (t.id === 'casename') { S.answers.name = t.value; touch(); scheduleCheck(); }
    else if (t.id === 'casefile') { openCaseFile(t.files[0]); t.value = ''; }
    else if (t.id === 'sheetfile') { readSheetFile(t.files[0]); t.value = ''; }
    else if (d.num && ctxOf(t) === 'f') { S.typingField = null; if (S.heldReset) { checkNow().catch(pageFailed); } }   // drawings follow the model
    else if (d.bandpos !== undefined) { checkNow().catch(pageFailed); }
    // SPEC30 package 11: a roll's construction shows or hides its wall (a tube only)
    else if (d.list === 'idle_rolls' && d.field === 'form' && ctxOf(t) === 'f') { S.focusSel = '[data-list="idle_rolls"][data-row="' + d.row + '"][data-field="form"]'; render(); }
    else if (d.nozlevel !== undefined) {
      var x = Number(t.value);
      if (t.value !== '' && isFinite(x)) { sendEdit({op: 'set_level', index: Number(d.nozlevel), level: x}, '#nz-' + d.nozlevel); }
      else { refreshViews(true); }
    }
    else if (d.nozedit === 'blocked') {
      var pn = parseNums(t.value);
      if (pn === undefined) { S.errors.blocked_nozzles = 'Type whole nozzle numbers separated by commas, for example 4, 12.'; markErrors(); updateSide(); }
      else { sendEdit({op: 'set_blocked', numbers: pn || []}, '#f-in-blocked_nozzles'); }
    }
    else if (d.wi) { S.whatif = S.whatif || {}; S.whatif[d.wi] = t.tagName === 'SELECT' ? t.value : Number(t.value); }
    else if (t.closest('[data-more]')) { /* details toggle handled below */ }
  });
  document.addEventListener('toggle', function (e) {
    var t = e.target;
    if (t.dataset && t.dataset.more) { S.openMore = S.openMore || {}; S.openMore[t.dataset.more] = t.open; }
    if (t.dataset && t.dataset.other) { S.otherOpen = t.open; }
    if (t.dataset && t.dataset.acline) { S.acOpen = S.acOpen || {}; S.acOpen[t.dataset.acline] = t.open; }
    if (t.dataset && t.dataset.trust) { S.trustOpen = t.open; }
    if (t.dataset && t.dataset.notes) { S.notesOpen = t.open; }
    if (t.dataset && t.dataset.nozlist) { S.nozListOpen = t.open; }
    if (t.dataset && t.dataset.group) { S.openGroups = S.openGroups || {}; S.openGroups[t.dataset.group] = t.open; }
    if (t.dataset && t.dataset.section) { S.openSections = S.openSections || {}; S.openSections[t.dataset.section] = t.open; }
    // a drawing in a fold just opened is drawn at the width it is shown at (package 5)
    if (t.open && t.querySelector && t.querySelector('svg[data-dwkey]') && fitDrawings()) {
      if (S.view === 'input') { refreshViews(true); } else if (app.querySelector('.result') && S.summary) { rerenderResult(); }
    }
  }, true);
  document.addEventListener('input', function (e) {
    var t = e.target, d = t.dataset;
    if (t.id === 'prod-filter') { S.prodFilter = t.value; var pos = t.selectionStart; render(); var f = document.getElementById('prod-filter'); f.focus(); f.setSelectionRange(pos, pos); return; }
    if (d.num) { if (ctxOf(t) === 'f') { S.typingField = d.num; } storeQuiet(d.num, t.value === '' ? null : Number(t.value), t); }
    else if (d.text) { storeQuiet(d.text, t.value.trim() === '' ? null : t.value, t); }
    else if (d.nums) { var p = parseNums(t.value); if (p !== undefined) { storeQuiet(d.nums, p, t); } }
    else if (d.list) {
      var q = Q[d.list], cur = clone((ctxOf(t) === 'p' ? PEND : FORM).get(q.id) || []), row = cur[Number(d.row)];
      var fk = d.fkind, v = t.tagName === 'SELECT' ? (t.value === '' ? null : t.value) : fk === 'numbers' ? (parseNums(t.value) || []) : fk === 'text' ? t.value : (t.value === '' ? null : Number(t.value));
      row[d.field] = v;
      // SPEC26: a value the person types is their own (the estimate's mark goes); a force they
      // type is a new reading (the keys of an older one go with it)
      if (q.id === 'route' && d.field === 'mean_flow_stress_pa' && row.mean_flow_stress_estimated) {
        delete row.mean_flow_stress_estimated; var b = t.parentNode.querySelector('.badge.est'); if (b) { b.remove(); }
      }
      if (q.id === 'route' && d.field === 'mean_flow_stress_pa' && ctxOf(t) === 'f') {
        // the estimate action follows the field: offered while it is empty
        var ea = t.parentNode.querySelector('.estact'), es = routeEstimate();
        if (v === null && !ea && es) { t.insertAdjacentHTML('afterend', '<button type="button" class="btn link estact" data-est-row="' + d.row + '">' + esc(es.action) + '</button>'); }
        if (v !== null && ea) { ea.remove(); }
      }
      if (q.id === 'route' && d.field === 'measured_roll_force_n') { ['measured_provenance', 'measured_forward_slip_fraction', 'measured_torque_per_work_roll_n_m'].forEach(function (k) { delete row[k]; }); }
      storeQuiet(q.id, cur, t);
    }
    else if (d.wait !== undefined) {          // SPEC30 package 11: a wait before a route pass
      var wr = waitRows();
      wr.forEach(function (r) { if (r.pass === d.wait) { r.wait_before_s = t.value === '' ? null : Number(t.value); } });
      storeQuiet('bp_waits', wr.some(function (r) { return isNum(r.wait_before_s); }) ? wr : null, t);
    }
    else if (d.bandpos !== undefined) { var bl = bandsList(); if (t.value !== '' && bandInRange(Number(t.value), t)) { bl[Number(d.bandpos)] = Number(t.value); setVal('band_positions', bl); } }
  });
  function storeQuiet(id, v, node) {
    if (ctxOf(node) === 'p') { S.pending[id] = v; var pb = app.querySelectorAll('.pending'); if (!pb.length) { rerenderResult(); } else { var html = pendingBar(); for (var i = 0; i < pb.length; i++) { pb[i].outerHTML = html; } } return; }
    setVal(id, v);
  }

  // keyboard on drawing marks
  // interface review E1: inside an input drawing the arrow keys go from mark to mark (in their
  // order across the strip), Home and End to the first and last; Enter on a band starts moving
  // it (arrow keys move it, Enter or Escape ends); Escape leaves the drawing
  function rvMove(t, how) {
    var svg = t.closest('svg'), items = Array.prototype.slice.call(svg.querySelectorAll('.rv'));
    items.sort(function (a, b) { return Number(a.getAttribute('data-x')) - Number(b.getAttribute('data-x')); });
    var k = items.indexOf(t), n = how === 'home' ? 0 : how === 'end' ? items.length - 1 : Math.max(0, Math.min(items.length - 1, k + how));
    rvFocus(items[n]);
  }
  function rvFocus(el) {
    var svg = el.closest('svg');
    svg.querySelectorAll('.rv').forEach(function (x) { x.setAttribute('tabindex', x === el ? '0' : '-1'); });
    S.rv = S.rv || {}; S.rv[svg.id] = el.getAttribute('data-rvk');
    el.focus({preventScroll: true});
  }
  function leaveDrawing(svg) {
    S.bandMove = null; hideTip();
    var all = Array.prototype.slice.call(app.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not(.hidden),select,textarea,summary,[tabindex="0"]'));
    var next = all.filter(function (x) { return !svg.contains(x) && x.getClientRects().length && (svg.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING); })[0];
    if (next) { next.focus(); }
  }
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('rv'))) { S.bandMove = null; }
    if (t.classList && t.classList.contains('rv')) { var svg = t.closest('svg'); S.rv = S.rv || {}; S.rv[svg.id] = t.getAttribute('data-rvk'); svg.querySelectorAll('.rv').forEach(function (x) { x.setAttribute('tabindex', x === t ? '0' : '-1'); }); }
  });
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    var isRv = t.classList && t.classList.contains('rv');
    if (isRv && t.dataset.band !== undefined && S.bandMove === Number(t.dataset.band)) {
      var i = Number(t.dataset.band), bl = bandsList().slice(), step = e.shiftKey ? 10 : 1;
      if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { bl[i] -= step; setBands(bl, i); e.preventDefault(); }
      else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { bl[i] += step; setBands(bl, i); e.preventDefault(); }
      else if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape') { S.bandMove = null; t.classList.remove('moving'); announce('Band ' + (i + 1) + ' placed'); e.preventDefault(); }
      else if (e.key === 'Delete' || e.key === 'Backspace') { S.bandMove = null; bl.splice(i, 1); setBands(bl); e.preventDefault(); }
      return;
    }
    if (isRv) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { rvMove(t, 1); e.preventDefault(); return; }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { rvMove(t, -1); e.preventDefault(); return; }
      if (e.key === 'Home' || e.key === 'End') { rvMove(t, e.key === 'Home' ? 'home' : 'end'); e.preventDefault(); return; }
      if (e.key === 'Escape') { leaveDrawing(t.closest('svg')); e.preventDefault(); return; }
      if (t.dataset.band !== undefined) {
        var j = Number(t.dataset.band);
        if (e.key === 'Enter' || e.key === ' ') { S.bandMove = j; t.classList.add('moving'); announce('Moving band ' + (j + 1) + ': the arrow keys move it by 1 mm, with Shift by 10 mm; Enter or Escape places it.'); e.preventDefault(); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') { var bl2 = bandsList().slice(); bl2.splice(j, 1); setBands(bl2); e.preventDefault(); return; }
      }
    }
    if (t.dataset && t.dataset.noz !== undefined && (e.key === 'Enter' || e.key === ' ')) {
      cycleNozzle(Number(t.dataset.noz)); e.preventDefault();
    } else if (t.id === 'bp-new' && e.key === 'Enter') {
      var nv = Number(t.value); if (t.value !== '' && isFinite(nv) && bandInRange(nv, t)) { t.value = ''; setBands(bandsList().concat([nv])); S.focusSel = '#bp-new'; }
      e.preventDefault();
    } else if (e.key === 'Escape' && S.delAsk && t.closest && t.closest('.delask')) {
      keepRun(); e.preventDefault();                     // SPEC28 4.7: Escape keeps the run
    } else if (e.key === 'Escape') {
      hideTip();
      // closing "Previous runs" puts focus back on the button that opened it
      if (S.drawer) { closeDrawer(); e.preventDefault(); }
    }
  });
  // interface review package 5 (E2, C2): each chart of a result is ONE tab stop; inside it the
  // arrow keys go from point to point (Home and End to the first and last), Escape leaves it.
  // The margin bars of one pass of the set-up table are one stop the same way. A tap on a
  // chart that misses a point picks the nearest point within reach (its value shows).
  function cgItems(g) { return Array.prototype.slice.call(g.querySelectorAll('.cg-i')); }
  function chartStops(root) {
    root = root || app;
    var groups = Array.prototype.slice.call(root.querySelectorAll('.result svg')).filter(function (s) { return !s.parentElement.closest('svg') && !s.querySelector('.rv'); });
    // SPEC28 package 9: the cells of the whole route are one stop too (the arrow keys move)
    groups = groups.concat(Array.prototype.slice.call(root.querySelectorAll('.result .passbody, .result .rmat')));
    groups.forEach(function (g) {
      var it = Array.prototype.slice.call(g.querySelectorAll(g.tagName.toLowerCase() === 'svg' ? '[data-tip][tabindex]' : g.classList.contains('rmat') ? '.rcell[data-tip]' : '.s2.mark[data-tip]'));
      if (!it.length) { return; }
      g.setAttribute('data-cg', it.length);
      it.forEach(function (x, i) { x.classList.add('cg-i'); x.setAttribute('tabindex', i ? '-1' : '0'); });
      // the stop says how to move inside it (screen readers read it with the first point)
      var first = it[0];
      if (it.length > 1 && !first.getAttribute('data-cg-said')) {
        first.setAttribute('data-cg-said', '1');
        first.setAttribute('aria-label', (first.getAttribute('aria-label') || first.getAttribute('data-tip') || '') + ' (point 1 of ' + it.length + '; the arrow keys go to the others)');
      }
    });
    hitAreas(root);
  }
  // SPEC28 5.5: on a phone or a touch screen every focusable mark of a result's charts has a tap
  // area of at least TAP_MIN px each way: an invisible rectangle in its group (the drawing does
  // not change; a tap on it picks the nearest point, as a tap beside a point does). A mark drawn
  // as one shape is put in a group first (the group takes its tab stop, tip and name). Marks in
  // a closed fold get theirs when the fold opens.
  var TAP_MIN = 34, TAP_MQ = '(max-width: 600px), (pointer: coarse)';
  function tapWide() { return !!(window.matchMedia && window.matchMedia(TAP_MQ).matches); }
  var MOVE_ATTR = /^(tabindex|role|aria-.*|data-.*)$/;
  function hitAreas(root) {
    if (!tapWide()) { return; }
    var marks = Array.prototype.slice.call((root || app).querySelectorAll('svg [tabindex]'))
      .filter(function (m) { return m.closest('.result') && !m.closest('[data-hit]') && m.tagName.toLowerCase() !== 'svg' && !m.classList.contains('rv'); });
    marks.forEach(function (m) {
      var box, ctm;
      try { box = m.getBBox(); ctm = m.getScreenCTM(); } catch (err) { return; }
      if (!ctm || (!box.width && !box.height)) { return; }          // not drawn (a closed fold)
      var sx = Math.abs(ctm.a) || 1, sy = Math.abs(ctm.d) || 1;
      if (box.width * sx >= TAP_MIN && box.height * sy >= TAP_MIN) { return; }
      var g = m;
      if (m.tagName.toLowerCase() !== 'g') {
        g = document.createElementNS(m.namespaceURI, 'g');
        Array.prototype.slice.call(m.attributes).forEach(function (at) {
          if (MOVE_ATTR.test(at.name)) { g.setAttribute(at.name, at.value); m.removeAttribute(at.name); }
        });
        ['mark', 'cg-i'].forEach(function (c) { if (m.classList.contains(c)) { g.classList.add(c); m.classList.remove(c); } });
        m.parentNode.insertBefore(g, m); g.appendChild(m);
      }
      var w = Math.max(box.width, TAP_MIN / sx), h = Math.max(box.height, TAP_MIN / sy);
      var hit = document.createElementNS(m.namespaceURI, 'rect');
      hit.setAttribute('class', 'hit'); hit.setAttribute('fill', 'transparent'); hit.setAttribute('stroke', 'none');
      hit.setAttribute('x', (box.x + box.width / 2 - w / 2).toFixed(1)); hit.setAttribute('y', (box.y + box.height / 2 - h / 2).toFixed(1));
      hit.setAttribute('width', w.toFixed(1)); hit.setAttribute('height', h.toFixed(1));
      g.appendChild(hit); g.setAttribute('data-hit', '1');
    });
  }
  document.addEventListener('toggle', function (e) { if (e.target.open && e.target.closest && e.target.closest('.result')) { hitAreas(e.target); } }, true);
  function cgMove(t, how) {
    var g = t.closest('[data-cg]'), items = cgItems(g);
    var k = items.indexOf(t), n = how === 'home' ? 0 : how === 'end' ? items.length - 1 : Math.max(0, Math.min(items.length - 1, k + how));
    items.forEach(function (x) { x.setAttribute('tabindex', x === items[n] ? '0' : '-1'); });
    items[n].focus({preventScroll: true});
    var r = items[n].getBoundingClientRect();
    if (r.top < 60 || r.bottom > window.innerHeight - 10) { items[n].scrollIntoView({block: 'nearest'}); }
  }
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('cg-i'))) { return; }
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { cgMove(t, 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { cgMove(t, -1); e.preventDefault(); }
    else if (e.key === 'Home' || e.key === 'End') { cgMove(t, e.key === 'Home' ? 'home' : 'end'); e.preventDefault(); }
    else if (e.key === 'Escape') { var g = t.closest('[data-cg]'); leaveDrawing(g); e.preventDefault(); e.stopPropagation(); }
  });
  // E4: the pass buttons are tabs: the arrow keys (Home, End) select the next pass and keep
  // the focus on its tab
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('ptab'))) { return; }
    var tabs = Array.prototype.slice.call(t.parentNode.querySelectorAll('.ptab')), k = tabs.indexOf(t), n = -1;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { n = (k + 1) % tabs.length; }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { n = (k - 1 + tabs.length) % tabs.length; }
    else if (e.key === 'Home') { n = 0; } else if (e.key === 'End') { n = tabs.length - 1; }
    if (n < 0) { return; }
    e.preventDefault();
    var pass = tabs[n].getAttribute('data-pass');
    pickPassTab(pass); rerenderResult();
    var nt = app.querySelector('.ptab[data-pass="' + pass.replace(/"/g, '\\"') + '"]'); if (nt) { nt.focus({preventScroll: true}); }
  });
  // the stop of a chart is the point last visited in it
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (t.classList && t.classList.contains('cg-i')) { cgItems(t.closest('[data-cg]')).forEach(function (x) { x.setAttribute('tabindex', x === t ? '0' : '-1'); }); }
  });
  document.addEventListener('pointerdown', function (e) {
    var svg = e.target.closest && e.target.closest('svg[data-cg]');
    if (!svg || (e.target.closest('.cg-i') && !e.target.classList.contains('hit'))) { return; }   // a tap on a tap area (5.5): the nearest point
    var best = null, bd = 30;
    cgItems(svg).forEach(function (x) {
      var r = x.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
      var d = Math.sqrt(dx * dx + dy * dy); if (d < bd) { bd = d; best = x; }
    });
    if (best) { e.preventDefault(); best.focus({preventScroll: true}); showTip(best); }
  });
  document.addEventListener('focusin', function (e) { if (e.target.getAttribute && e.target.getAttribute('data-tip')) { showTip(e.target); } });
  document.addEventListener('focusout', hideTip);
  // a tooltip never stays behind at an old place: it follows its focused mark, or goes
  window.addEventListener('scroll', function () {
    var a = document.activeElement;
    if (a && a.getAttribute && a.getAttribute('data-tip')) { showTip(a); } else { hideTip(); }
  }, {passive: true});
  document.addEventListener('pointerover', function (e) { var m = e.target.closest && e.target.closest('[data-tip]'); if (m && e.pointerType === 'mouse') { showTip(m); } });
  document.addEventListener('pointerout', function (e) { if (e.target.closest && e.target.closest('[data-tip]')) { hideTip(); } });

  // pointer: place and drag bands on the input strip
  var drag = null;
  document.addEventListener('pointerdown', function (e) {
    var svg = e.target.closest && e.target.closest('#strip-input');
    if (!svg) { return; }
    var band = e.target.closest('[data-band]');
    if (band) {
      drag = {i: Number(band.dataset.band), svg: svg, moved: false};
      band.classList.add('drag');
      svg.setPointerCapture(e.pointerId); e.preventDefault();
    } else if (e.target.closest('[data-strip]')) {
      setBands(bandsList().concat([svgMm(svg, e)]), bandsList().length);
      announce('Band added at ' + Math.round(svgMm(svg, e)) + ' mm');
    }
  });
  document.addEventListener('pointermove', function (e) {
    if (!drag) { return; }
    var mm = svgMm(drag.svg, e), wmm = Number(drag.svg.dataset.width) * 1000;
    mm = Math.max(0, Math.min(wmm, Math.round(mm)));
    var r = drag.svg.querySelector('[data-band="' + drag.i + '"]');
    var sx = Number(drag.svg.dataset.sx), ml = Number(drag.svg.dataset.ml), edge = Number(drag.svg.dataset.edge);
    var w = Number(r.getAttribute('width'));
    r.setAttribute('x', ml + (edge + mm / 1000) * sx - w / 2);
    drag.mm = mm; drag.moved = true;
  });
  document.addEventListener('pointerup', function () {
    if (!drag) { return; }
    var d = drag; drag = null;
    if (d.moved) { var bl = bandsList().slice(); bl[d.i] = d.mm; setBands(bl, d.i); }
  });

  // ------------------------------------------------------------------ actions
  function openCaseFile(file) {
    if (!file) { return; }
    if (file.size > 900 * 1024) { alertBox('This file is too large for a case file.'); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var c;
      try { c = JSON.parse(reader.result); } catch (err) { alertBox('This file is not a JSON case file. Choose a band case file (.json).'); return; }
      var req = ++S.openReq, rev = S.rev;
      api('POST', '/api/case/open', {case_file: c}).then(function (r) {
        if (req !== S.openReq) { return; }                // a later file was chosen
        if (rev !== S.rev) { S.banner = 'The case file was not opened: the answers changed while it was being checked. Open it again if you still want it.'; if (S.view === 'input') { render(); } return; }
        if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The case file could not be opened. Choose a file this app saved.'); return; }
        var n = givenCount('file');
        (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', document.getElementById('f-preset')) : Promise.resolve(true)).then(function (ok) {
          if (!ok || rev !== S.rev) { return; }
          S.caseFile = c;
          var info = r.data.preset; info.id = 'case_file';
          S.presetsExtra = S.presetsExtra.filter(function (p) { return p.id !== 'case_file'; }).concat([info]);
          setPreset('case_file'); S.bannerSpot = S.view === 'input' && S.step === 'mill' ? 'mill' : null; render(); showLoaded();
        }).catch(pageFailed);
      }).catch(pageFailed);
    };
    reader.readAsText(file);
  }

  function productDefaults() {
    var pid = val('product'); if (!pid) { return; }
    var b = {product: pid};
    if (isNum(val('exit_gauge')) && S.touched.exit_gauge) { b.exit_thickness_m = val('exit_gauge') / 1e6; }
    if (isNum(val('entry_gauge')) && S.touched.entry_gauge) { b.entry_thickness_m = val('entry_gauge') / 1e6; }
    S.productInfo = 'Looking up typical values…'; render();
    var req = ++S.defaultsReq, rev = S.rev;
    api('POST', '/api/product-defaults', b).then(function (r) {
      if (req !== S.defaultsReq) { return; }             // a later lookup was asked for
      if (rev !== S.rev) { S.productInfo = 'The answers changed while the typical values were looked up, so they were not filled in. Press the button again.'; if (S.view === 'input') { render(); } return; }
      if (r.status !== 200) { S.productInfo = esc((r.data.error || {}).text || 'No typical values found.'); render(); return; }
      var v = r.data.values;
      Object.keys(v).forEach(function (k) {
        if (!Q[k] || v[k] === null) { return; }
        if (k === 'product') { return; }
        if (k === 'flow_stress') { S.answers.pass_flow_stress_estimated = false; }
        S.answers.values[k] = v[k];
        if (Q[k].origin_tracked) { S.answers.origins[k] = 'estimated'; }
        S.suggested[k] = true; S.touched[k] = true;
      });
      delete S.suggested.alloy_stated;
      touch();
      var kind = r.data.mill_kind, cur = preset();
      S.productInfo = 'Filled in ' + esc(r.data.label) + '. They are marked "suggested — confirm" until you change or confirm them.' +
        (cur.kind === 'mill' && cur.id !== kind + '_mill' ? ' This product is usually rolled on a ' + kind + ' mill: you may want the typical ' + kind + ' mill in step 3.' : '');
      scheduleCheck(); render();
    }).catch(pageFailed);
  }

  function tryWhatIf() {
    var a = S.runAnswers ? S.runAnswers.values : {}, w = S.whatif || {}, ch = {};
    ['exit_gauge', 'exit_speed', 'exit_tension'].forEach(function (k) {
      var inp = document.getElementById('wi-' + k); var v = inp && inp.value !== '' ? Number(inp.value) : null;
      if (isNum(v) && v !== a[k]) { ch[k] = v; }
    });
    S.whatifError = null;
    if (isNum(ch.exit_gauge) && (ch.exit_gauge <= 0 || ch.exit_gauge >= a.entry_gauge)) { S.whatifError = 'The exit gauge must stay above 0 and below the entry gauge (' + sig(a.entry_gauge, 4) + ' µm).'; }
    if (isNum(ch.exit_tension) && ch.exit_tension < 0) { S.whatifError = 'The exit tension must be 0 or more.'; }
    if (isNum(ch.exit_speed) && (ch.exit_speed <= 0 || ch.exit_speed > 12000)) { S.whatifError = 'The speed must be above 0 and at most 12000 m/min.'; }
    var nozSel = document.getElementById('wi-noz');
    if (nozSel && nozSel.value !== '') {
      var g = S.resultGeometry, lv = g.nozzles.map(function (n) { return n.level; });
      lv[Number(nozSel.value)] = document.getElementById('wi-nozstate').value === 'blocked' ? 0 : M.weak_nozzle_level;
      ch.nozzle_levels = lv;
    }
    if (!Object.keys(ch).length && !S.whatifError) { S.whatifError = 'Change at least one value first.'; }
    if (S.whatifError) { rerenderResult(); return; }
    var words = Object.keys(ch).map(function (k) {
      return k === 'nozzle_levels' ? 'nozzle ' + (Number(nozSel.value) + 1) + ' ' + document.getElementById('wi-nozstate').value :
        qWord(Q[k]) + ' ' + fmtVal(Q[k], a[k]) + ' → ' + fmtVal(Q[k], ch[k]);
    });
    var before = S.summary, baseRun = S.run, nav = S.nav;
    startCall('/api/runs/' + S.run.id + '/variant', {changes: ch, profile: S.run.profile, kind: 'what_if', label: (S.run.stored_name || S.run.name || '') + ' (what-if)'}, nav).then(function (r) {
      if (nav !== S.nav) { return; }                     // another run or view opened since
      if (r.status === 404) { goneOr(baseRun.id, function () { S.whatifError = (r.data.error || {}).text; rerenderResult(); }); return; }
      if (r.status !== 202) { S.whatifError = (r.data.error || {}).text; rerenderResult(); return; }
      var id = r.data.id;
      S.inlineRun = id;
      var sec = app.querySelector('[data-trywhatif]'); if (sec) { sec.disabled = true; sec.textContent = 'Running the what-if…'; }
      (function wait() {
        api('GET', '/api/runs/' + id).then(function (s) {
          if (nav !== S.nav) { if (S.inlineRun === id) { S.inlineRun = null; } return; }   // the what-if stays in "Previous runs"
          if (s.status === 0) { if (sec) { sec.textContent = CONN_LINE; } setTimeout(wait, 2000); return; }   // SPEC28 4.1
          if (s.status !== 200) { if (S.inlineRun === id) { S.inlineRun = null; } S.whatifError = (s.data.error || {}).text || 'The what-if did not finish.'; rerenderResult(); return; }
          watchUpdate(s.data.run, true);
          var st = s.data.run.status;
          if (st === 'queued' || st === 'running') { setTimeout(wait, 700); if (sec) { sec.textContent = 'Running the what-if… ' + Math.round(s.data.run.elapsed_s || 0) + ' s'; } return; }
          if (S.inlineRun === id) { S.inlineRun = null; }
          if (st !== 'done') { S.whatifError = (s.data.run.error || {}).text || 'The what-if did not finish.'; rerenderResult(); return; }
          var after = s.data.summary;
          S.compare = {before: before, after: after, afterId: id, changes: words, diff: after.compared_with_base ? after.compared_with_base.text : ''};
          rerenderResult(); var c = app.querySelector('.compare'); if (c) { c.scrollIntoView({block: 'start'}); }
        }).catch(pageFailed);
      })();
    }).catch(pageFailed);
  }

  // SPEC28 4.2, 4.7: the list of "Previous runs" (the newest 100 and the total); a list that
  // could not be read says so with a retry, never "No runs yet"
  function refreshRuns(keepFocus) {
    api('GET', '/api/runs').then(function (r) {
      if (r.status === 200) { S.runs = r.data.runs; S.runsTotal = isNum(r.data.total) ? r.data.total : r.data.runs.length; S.runsBad = false; }
      else {
        S.runsBad = true;
        if (r.status === 0) { whenBack('runs', function () { if (S.drawer) { refreshRuns(true); } }); }
      }
      var wasOpen = !!document.getElementById('drawer');
      renderDrawer();          // SPEC28 5.3: opening it focuses the first run (renderDrawer)
      if (S.drawer && wasOpen && !keepFocus) { var c = document.querySelector('#drawer [data-open-run]') || document.querySelector('#drawer button'); if (c) { c.focus(); } }
    }).catch(pageFailed);
  }
  // SPEC28 5.3: Escape and "Close": the dialog closes and the focus goes back to "Previous runs"
  function closeDrawer() {
    if (!S.drawer && !document.getElementById('drawer')) { return; }
    S.drawer = false; renderDrawer();
    var ob = document.querySelector('[data-drawer="1"]'); if (ob) { ob.focus({preventScroll: true}); }
  }
  // SPEC28 4.7 (O11): delete one run, after a question on the page itself, no undo; never a run
  // that waits or runs (the app refuses it as well). Asked in "Previous runs" (S.delAsk.where
  // 'drawer') or under "Take it with you" on its result ('result')
  function runName(id) {
    var r = S.runs.filter(function (x) { return x.id === id; })[0] || (S.run && S.run.id === id ? S.run : null);
    return r ? r.name || '' : '';
  }
  function delAskHtml(id) {
    var a = S.delAsk;
    if (!a || a.id !== id) { return ''; }
    return '<div class="delask" role="group" aria-labelledby="delq-' + id + '"><p id="delq-' + id + '">Delete the run "' + esc(a.name) + '"? Its folder is removed from this computer. This cannot be undone.</p>' +
      (a.error ? '<p class="err" role="alert">' + esc(a.error) + '</p>' : '') +
      '<div class="askbtns"><button type="button" class="btn" data-del-keep="1">Keep it</button>' +
      '<button type="button" class="btn danger" data-del-yes="' + id + '"' + (a.busy ? ' disabled' : '') + '>' + (a.busy ? 'Deleting…' : 'Delete the run') + '</button></div></div>';
  }
  function paintDelAsk() {
    if (!S.delAsk) { return; }
    if (S.delAsk.where === 'drawer') { renderDrawer(); }
    else { var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = delAskHtml(S.delAsk.id); } }
  }
  function askDelete(id, btn) {
    S.delAsk = {id: id, name: runName(id), where: btn.closest('#drawer') ? 'drawer' : 'result', error: null, busy: false};
    S.delDone = null;
    if (S.delAsk.where === 'drawer') { renderDrawer(); } else {
      var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = delAskHtml(id); }
    }
    var k = document.querySelector('.delask [data-del-keep]'); if (k) { k.focus({preventScroll: true}); k.closest('.delask').scrollIntoView({block: 'nearest'}); }
  }
  function keepRun() {
    var a = S.delAsk; if (!a) { return; }
    S.delAsk = null;
    if (a.where === 'drawer') { renderDrawer(); } else { var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = ''; } }
    var b = document.querySelector('[data-del-ask="' + a.id + '"]'); if (b) { b.focus({preventScroll: true}); }
  }
  function deleteRun(id, btn) {
    var a = S.delAsk;
    if (!a || a.id !== id || a.busy) { return; }
    a.busy = true; a.error = null; paintDelAsk();
    api('POST', '/api/runs/' + id + '/delete', {}).then(function (r) {
      if (S.delAsk !== a) { return; }
      a.busy = false;
      if (r.status !== 200 && r.status !== 404) {
        a.error = r.status === 0 ? 'The app does not answer; the run was not deleted. Try again when it answers.' : (r.data.error || {}).text || 'The run could not be deleted. Try again.';
        paintDelAsk();
        var y = document.querySelector('.delask [data-del-yes]'); if (y) { y.focus({preventScroll: true}); }
        return;
      }
      // deleted now (200), or already (404: deleted in another window)
      S.delAsk = null;
      S.delDone = (r.status === 200 ? 'Deleted the run "' : 'The run "') + a.name + (r.status === 200 ? '".' : '" was already deleted.');
      S.runs = S.runs.filter(function (x) { return x.id !== id; });
      if (isNum(S.runsTotal) && S.runsTotal > 0) { S.runsTotal -= 1; }
      if (S.active[id]) { delete S.active[id]; paintMark(); }
      if (S.doneRun && S.doneRun.id === id) { clearDone(); }
      var shown = S.view === 'run' && S.run && S.run.id === id;
      if (a.where === 'result' || shown) { renderGone(true); }
      if (S.drawer) {
        renderDrawer(); refreshRuns(true);
        var dn = document.getElementById('deldone'); if (dn) { dn.focus({preventScroll: true}); dn.scrollIntoView({block: 'nearest'}); }
      }
    }).catch(pageFailed);
  }
  // package 3 (finding 5): a starting point or worked example replaces answers only after asking
  // when the person gave any ("This replaces 3 answers you gave"); no question when none is lost
  function pickPreset(id, sel) {
    var tgt = M.presets.concat(S.presetsExtra).filter(function (x) { return x.id === id; })[0];
    if (!tgt || id === S.presetId) { return; }
    var n = givenCount(tgt.kind);
    (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', sel) : Promise.resolve(true)).then(function (ok) {
      if (!ok) { return; }
      setPreset(id); S.bannerSpot = S.view === 'input' && S.step === 'mill' ? 'mill' : null; render(); showLoaded();
      var s2 = document.getElementById('f-preset'); if (s2) { s2.focus({preventScroll: true}); }
    }).catch(pageFailed);
  }
  // the "Loaded ..." notice where the person is looking: under the select, brought into view
  // when it is off the screen (finding 5, bug 11)
  function showLoaded() {
    var bn = S.banner && (document.getElementById('loaded-here') || app.querySelector('.banner[role=status]'));
    if (!bn) { return; }
    var rb = document.querySelector('.runbar'), r = bn.getBoundingClientRect();
    if (r.top < 0 || r.bottom > window.innerHeight - (rb ? rb.offsetHeight : 0)) { bn.scrollIntoView({block: 'start'}); }
  }
  // a link under the front cards: the example on its own way in, at its first step, ready to run
  function loadExample(id, btn) {
    var p = M.presets.filter(function (x) { return x.id === id; })[0];
    if (!p) { return; }
    var n = givenCount('example');
    (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', btn) : Promise.resolve(true)).then(function (ok) {
      if (!ok) { return; }
      S.wayIn = p.way_in || 'causes'; touch();
      setPreset(id);
      goStep(stepIds()[0]);
      var bn = app.querySelector('.banner[role=status]');
      if (bn) { bn.setAttribute('tabindex', '-1'); bn.focus({preventScroll: true}); }
    }).catch(pageFailed);
  }
  function newScreening(btn) {
    // finding 10: asked first when answers would be lost
    var n = givenCount('example');
    if (n) {
      askFirst('Start a new screening? This clears ' + answersWord(n) + ' you gave.', 'Clear them', 'Keep my answers', btn).then(function (ok) { if (ok) { newScreeningNow(); } }).catch(pageFailed);
      return;
    }
    newScreeningNow();
  }
  function newScreeningNow() {
    S.bannerBack = null;
    S.answers = {values: {}, origins: {}, own_mill: false, name: ''}; S.touched = {}; S.presetId = 'foil_mill';
    setPreset('foil_mill'); S.banner = null; S.runAnswers = null; S.runTried = false; S.step = 'see'; S.wayIn = null; S.setupPass = null;
    stopPoll(); renderFront(); ssDel(); schedulePersist();
  }
  // SPEC24 package 10: a card of the front screen opens the first step of its way in; the answers
  // given so far are kept ("Change what you want to solve" never loses them)
  function chooseWay(id) {
    var w = M.ways_in.filter(function (x) { return x.id === id; })[0];
    if (!w) { return; }
    var changed = S.wayIn !== id;
    S.wayIn = id; S.view = 'input';
    if (changed) { touch(); scheduleCheck(); }
    goStep(changed || stepIds().indexOf(S.step) < 0 ? w.first_step : S.step);
  }
  // issue 99: a kind of fault on the front page is the answer of step 1's kind question, given as
  // its own choice there gives it (bands is "nothing chosen"), and opens that step
  function chooseKind(kind) {
    var v = kind === 'bands' ? null : kind;
    if (!same(val('fault_kind') || null, v)) { setVal('fault_kind', v); }
    S.step = 'see';
    chooseWay('causes');
  }

  document.addEventListener('scroll', function (e) { if (e.target.classList && e.target.classList.contains('rb-chips')) { barFade(); } }, true);
  // SPEC28 5.4: the skip link (the first element of the page) puts the focus on the content; the
  // address stays as it is (a "#app" in it would be one more history entry)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.skip');
    if (!a) { return; }
    e.preventDefault(); app.focus();
  });
  window.addEventListener('beforeprint', function () { app.querySelectorAll('details.notesfold:not([open]),.srow .rdet:not([open])').forEach(function (d) { d.open = true; d.setAttribute('data-print-opened', '1'); }); });
  window.addEventListener('afterprint', function () { app.querySelectorAll('details[data-print-opened]').forEach(function (d) { d.open = false; d.removeAttribute('data-print-opened'); }); });
  window.addEventListener('afterprint', onePageGone);
  var lastW = window.innerWidth;
  window.addEventListener('resize', function () {
    if (Math.abs(window.innerWidth - lastW) < 40) { return; }
    lastW = window.innerWidth;
    clearTimeout(S.resizeT);
    S.resizeT = setTimeout(function () { S.dwFix = null; if (S.view === 'input' || S.view === 'front') { render(); } else if (S.summary && S.run && S.run.status === 'done') { rerenderResult(); } }, 250);
  });

  // ------------------------------------------------------------------ the installed program (SPEC28 package 7)
  // 7.2: "Quit the app" (desktop mode only). With a run waiting or running it asks first; then
  // POST /api/quit and the page says the app has stopped. A reply that never comes is taken as
  // stopped too (the app may have gone before it answered).
  var QUIT_ASK = 'A run is going. Quitting stops it; it will be listed as interrupted.';
  function quitApp(btn) {
    if (S.stopped || S.quitting) { return; }
    S.quitting = true;
    api('GET', '/api/runs').then(function (r) {
      var going = Object.keys(S.active).length > 0 || (r.status === 200 && (r.data.runs || []).some(function (m) { return m.status === 'queued' || m.status === 'running'; }));
      return going ? askFirst(QUIT_ASK, 'Quit the app', 'Keep it running', btn) : true;
    }).then(function (ok) {
      if (!ok) { S.quitting = false; return null; }
      return api('POST', '/api/quit', {}).then(function (r) {
        S.quitting = false;
        if (r.status === 200 || r.status === 0) { renderStopped(r.status === 200 ? r.data.unfinished_runs : 0); }
        else { alertBox((r.data.error || {}).text || 'The app could not be stopped.'); }
      });
    }).catch(function (err) { S.quitting = false; pageFailed(err); });
  }
  function renderStopped(unfinished) {
    S.stopped = true;
    stopPoll(); holdCheck();
    if (watchT) { clearInterval(watchT); watchT = null; }
    if (ALIVE.timer) { clearInterval(ALIVE.timer); ALIVE.timer = null; }
    if (CONN.timer) { clearTimeout(CONN.timer); CONN.timer = null; }
    CONN.down = false; CONN.then = {};
    S.drawer = false; renderDrawer(); hideNote();
    ['connbar', 'errbar'].forEach(function (id) { var n = document.getElementById(id); if (n) { n.remove(); } });
    document.querySelectorAll('.topbar button, .topbar .runmark').forEach(function (n) { n.remove(); });
    document.title = 'The app has stopped';
    app.innerHTML = '<div class="wrap"><section class="card stopped" role="status"><h2 tabindex="-1" id="stopped-h">The app has stopped.</h2>' +
      '<p>You can close this window.</p>' + (unfinished > 0 ? '<p class="small soft">The run that was going is listed as interrupted when you start the app again.</p>' : '') + '</section></div>';
    var h = document.getElementById('stopped-h'); if (h) { h.focus({preventScroll: true}); }
    window.scrollTo(0, 0);
  }
  // 7.8: "Open the runs folder", "Open the log folder": the app opens its own folder
  function openFolder(which, btn) {
    if (which !== 'runs' && which !== 'logs') { return; }
    btn.disabled = true;
    api('POST', '/api/open-folder', {which: which}).then(function (r) {
      btn.disabled = false;
      if (r.status === 200) { announce(which === 'runs' ? 'The runs folder was opened.' : 'The log folder was opened.'); }
      else { alertBox((r.data.error || {}).text || 'The folder could not be opened.'); }
    }).catch(pageFailed);
  }
  // 7.3: while this page is open it tells the app every 30 s (the app stops by itself after 15
  // minutes without a page and without a run)
  var ALIVE = {ms: 30000, timer: null};
  function startAlive() {
    if (ALIVE.timer) { return; }
    ALIVE.timer = setInterval(function () { if (!S.stopped && !CONN.restarted) { api('POST', '/api/alive', {}).catch(pageFailed); } }, ALIVE.ms);
  }
  // 7.7: the version at the foot of every screen
  function versionLine() {
    var pkg = (M.engine || {}).package || '', d = M.desktop;
    if (!d) { return pkg === 'source checkout' ? 'physicroll, source checkout' : 'physicroll ' + pkg; }
    var b = d.build || {}, bits = [];
    if (b.commit && b.commit !== 'unknown') { bits.push('build ' + String(b.commit).slice(0, 7)); }
    if (b.build_date) { bits.push(String(b.build_date).slice(0, 10)); }
    return M.engine.app.name + ' ' + (d.version || pkg) + (bits.length ? ' (' + bits.join(', ') + ')' : '');
  }

  // ------------------------------------------------------------------ start
  function topbar() {
    var bar = document.createElement('header');
    bar.className = 'topbar';
    bar.innerHTML = '<div class="brand"><h1>' + esc(M.engine.app.name) + '</h1><small>' + esc(M.engine.app.subtitle) + '</small></div>' +
      '<p class="appline">' + esc(M.engine.app.line) + '</p>' +
      '<button type="button" class="btn" data-new="1">New screening</button><button type="button" class="btn prevbtn" data-drawer="1">Previous runs<span class="runmark" hidden></span></button>' +
      (M.desktop ? '<button type="button" class="btn quitbtn" data-quit="1">Quit the app</button>' : '') +
      '<span class="sr" id="runmark-live" aria-live="polite"></span>';
    document.body.insertBefore(bar, app);
    m3dToggle(bar);                     // issue 97: the toggle "3D view" (06k_mill3d.js); it looks for itself in the page
    var foot = document.createElement('footer');
    foot.className = 'appfoot'; foot.textContent = versionLine();
    document.body.insertBefore(foot, app.nextSibling);
    if (M.desktop) { startAlive(); }
    // SPEC28 4.1, 4.2: the connection bar (hidden while the app answers)
    var conn = document.createElement('div');
    conn.id = 'connbar'; conn.className = 'connbar'; conn.setAttribute('role', 'status'); conn.hidden = true;
    document.body.insertBefore(conn, app);
    paintConn();
    var note = document.createElement('div');
    note.id = 'donenote'; note.className = 'donenote'; note.setAttribute('role', 'status'); note.setAttribute('aria-live', 'polite');
    note.addEventListener('click', function (e) { if (e.target.closest('[data-note-close]')) { hideNote(); var b = document.querySelector('[data-drawer="1"]'); if (b) { b.focus({preventScroll: true}); } } });
    document.body.appendChild(note);
  }

  // ------------------------------------------------------------------ runs going on (package 3)
  // finding 4: while any run is going, a small "running, 45 s" mark on "Previous runs" on every
  // screen; when it ends where the person is not looking, the mark says "done", the tab title
  // starts with "Done - " and a notice offers "Open the result", all until the result is opened.
  // Each is announced politely; nothing takes the focus.
  var watchT = null;
  function watchUpdate(run, silent) {
    if (!run || !run.id) { return; }
    var was = S.active[run.id], going = run.status === 'queued' || run.status === 'running';
    if (going) {
      S.active[run.id] = {id: run.id, name: run.name || '', status: run.status, elapsed: isNum(run.elapsed_s) ? run.elapsed_s : 0, at: Date.now()};
      if (!was) { say('A run is going: "' + (run.name || '') + '".'); }
      if (!watchT) { watchT = setInterval(watchTick, 1000); }
    } else if (was) {
      delete S.active[run.id];
      if (!silent) { finished(run); }
      // package 3 fix: "Back to the run" becomes "Back to the result" once it is done
      app.querySelectorAll('.backres[data-open-run="' + run.id + '"]').forEach(function (b) { b.textContent = 'Back to the result'; });
    }
    paintMark();
  }
  // package 3 fix: the waiting view's counter and the mark read one clock with one rounding
  function runSeconds(id) {
    var a = S.active[id];
    return a ? Math.round(a.status === 'running' ? a.elapsed + (Date.now() - a.at) / 1000 : 0) : null;
  }
  function watchTick() {
    var ids = Object.keys(S.active);
    if (!ids.length) { clearInterval(watchT); watchT = null; paintMark(); return; }
    ids.forEach(function (id) {
      var a = S.active[id];
      // the waiting view (and a what-if waiting on its result) ask for this run themselves
      if ((S.view === 'run' && S.run && S.run.id === id && S.poll) || S.inlineRun === id || a.busy || CONN.down) { return; }
      a.busy = true;
      api('GET', '/api/runs/' + id).then(function (r) {
        if (S.active[id]) { S.active[id].busy = false; }
        if (r.status === 200) { watchUpdate(r.data.run); } else if (r.status === 404) { delete S.active[id]; paintMark(); }
      }).catch(pageFailed);
    });
    paintMark();
  }
  function finished(run) {
    var viewing = S.view === 'run' && S.run && S.run.id === run.id;
    if (viewing && !document.hidden) { return; }           // the result opens in front of the person
    S.doneRun = {id: run.id, name: run.name || '', ok: run.status === 'done'};
    paintTitle(); paintMark();
    if (!viewing) { showNote(); } else { say('The run "' + S.doneRun.name + '" is done.'); }
  }
  function clearDone() { S.doneRun = null; paintTitle(); paintMark(); hideNote(); }
  function say(t) { var l = document.getElementById('runmark-live'); if (l) { l.textContent = t; } }
  function paintMark() {
    var m = document.querySelector('.topbar .runmark');
    if (!m) { return; }
    var list = Object.keys(S.active).map(function (k) { return S.active[k]; });
    var run = list.filter(function (a) { return a.status === 'running'; })[0], txt = '', cls = '';
    if (list.length && (CONN.down || CONN.restarted)) { txt = 'not answering'; cls = 'off'; }      // SPEC28 4.1
    else if (run) { txt = 'running, ' + runSeconds(run.id) + ' s'; cls = 'on'; }
    else if (list.length) { txt = 'waiting'; cls = 'on'; }
    else if (S.doneRun) { txt = S.doneRun.ok ? 'done' : 'stopped'; cls = 'done'; }
    if (m.textContent !== txt) { m.textContent = txt; }
    m.className = 'runmark ' + cls; m.hidden = !txt;
    var e = document.getElementById('elapsed');
    if (e && S.view === 'run' && S.run && S.active[S.run.id] && !CONN.down) { var sec = runSeconds(S.run.id) + ' s'; if (e.textContent !== sec) { e.textContent = sec; } }
  }
  function showNote() {
    var n = document.getElementById('donenote'), d = S.doneRun;
    if (!n || !d) { return; }
    n.innerHTML = '<p><span>' + (d.ok ? 'The run "' + esc(d.name) + '" is done.' : 'The run "' + esc(d.name) + '" did not finish.') + '</span>' +
      '<span class="nbtns"><button type="button" class="btn primary" data-open-run="' + esc(d.id) + '">' + (d.ok ? 'Open the result' : 'Open it') + '</button>' +
      '<button type="button" class="btn" data-note-close="1">Close</button></span></p>';
    n.classList.add('on'); positionNote();
  }
  function hideNote() { var n = document.getElementById('donenote'); if (n) { n.classList.remove('on'); n.innerHTML = ''; } }
  // the notice sits above the run bar of the steps, never over it
  function positionNote() {
    var n = document.getElementById('donenote'); if (!n) { return; }
    var rb = document.querySelector('.runbar');
    n.style.bottom = ((rb ? rb.offsetHeight : 0) + 12) + 'px';
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && S.doneRun && S.view === 'run' && S.run && S.run.id === S.doneRun.id && S.run.status !== 'queued' && S.run.status !== 'running') { clearDone(); }
  });
  // runs already going when the page opens (another tab, or before a reload)
  function watchInit() {
    api('GET', '/api/runs').then(function (r) {
      if (r.status === 0) { whenBack('watch', watchInit); }
      if (r.status !== 200) { return; }
      (r.data.runs || []).forEach(function (m) { if (m.status === 'queued' || m.status === 'running') { watchUpdate(m); } });
    }).catch(pageFailed);
  }
  // finding 10: after a reload the screen of the address, with the answers not yet run
  function restoreWords(info) {
    var t = [];
    if (info.restored) { t.push(info.ran ? 'Restored the answers of the run you started last.' : 'Restored ' + answersWord(info.restored) + ' you had not run yet.'); }
    if (info.dropped.length) { t.push('Left out, no longer accepted by this version of the app: ' + info.dropped.join(', ') + '.'); }
    if (info.lost_file) { t.push('The case file you had opened is not kept over a reload: open it again under "Start from".'); }
    if (info.lost_preset) { t.push('The starting point you had is no longer offered, so your answers were not put back.'); }
    return t.join(' ') || null;
  }
  function startFromStore() {
    var st = stateFromUrl(), saved = ssGet();
    // issue 100: the app's own address after a run is a fresh start
    if (st.screen === 'front' && saved && saved.ran) { ssDel(); saved = null; }
    if (st.screen === 'front' && !saved) { return false; }
    restoreUnsent(saved).then(function (info) {
      if (info) { S.banner = restoreWords(info); }
      if (st.screen === 'run') { openRun(st.id); }
      else if (st.screen === 'step' && M.ways_in.some(function (w) { return w.id === st.way; })) {
        if (S.wayIn !== st.way) { S.wayIn = st.way; touch(); }
        scheduleCheck(); goStep(stepIds().indexOf(st.step) >= 0 ? st.step : stepIds()[0]);
      } else { renderFront(); }
    }).catch(pageFailed);
    return true;
  }
  // SPEC28 4.1: the questions read at start; while the app does not answer, the page says so
  // and starts when it answers
  function onMeta(fn) {
    return api('GET', '/api/meta').then(function (r) {
      if (r.status === 0) {
        app.innerHTML = '<div class="wrap"><section class="card running" role="status"><div class="runhead"><div class="spinner" aria-hidden="true"></div><div><h2>Starting</h2><p class="connline"><strong>' + CONN_LINE + '</strong></p></div></div></section></div>';
        whenBack('start', function () { onMeta(fn); });
        return;
      }
      fn(r);
    }).catch(pageFailed);
  }
  onMeta(function (r) {
    if (r.status !== 200) { app.innerHTML = '<div class="wrap"><div class="card errorbox" role="alert"><p>' + esc((r.data.error || {}).text || 'The app could not start.') + '</p></div></div>'; return; }
    M = r.data;
    M.questions.forEach(function (q) { Q[q.id] = q; });
    (M.recipe_questions || []).forEach(function (q) { Q[q.id] = q; });   // SPEC27 package 7: set-up path only
    topbar();
    setPreset('foil_mill');
    S.banner = null;
    watchInit();
    var back = afterReload();                    // SPEC28 4.2: reopened after a restart of the app
    if (back && back.drawer) { S.drawer = true; refreshRuns(); }
    if (startFromStore()) { return; }
    renderFront();
  });
})();
'''
