"""
Shorts Maker - the web page (HTML, CSS and JavaScript in one string).

It lives in a .py file so the built-in updater can deliver it. License: MIT (see LICENSE)
"""

PAGE = r"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>Shorts Maker</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Space+Grotesk:wght@400;500;600;700&display=swap">
<style>
:root{--bg:#04050b;--bg2:rgba(6,9,22,.78);--card:rgba(14,19,40,.62);--card2:rgba(28,36,72,.55);--line:rgba(120,150,255,.16);
--text:#eef2ff;--muted:#8f9bc0;--accent:#a855f7;--accent2:#22e4ff;--pink:#ff3ecf;--ok:#3df5a7;--bad:#ff5c8a;--warn:#ffd23f;
--r:18px;--glow:0 0 0 1px rgba(34,228,255,.35),0 0 24px rgba(34,228,255,.18);color-scheme:dark}
*{box-sizing:border-box}
html{background:var(--bg)}
body{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--text);
background:radial-gradient(900px 500px at 85% -10%,rgba(139,108,255,.16),transparent 60%),radial-gradient(700px 400px at -10% 0%,rgba(34,211,238,.09),transparent 60%),var(--bg);min-height:100vh}
a{color:var(--accent2)}
code{background:var(--card2);padding:1px 6px;border-radius:6px;font-size:.9em}
header.top{position:sticky;top:0;z-index:20;background:rgba(10,12,17,.82);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.top .in{max-width:1180px;margin:0 auto;padding:12px 20px;display:flex;align-items:center;gap:20px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:700;font-size:18px;letter-spacing:-.01em}
.logo{width:30px;height:30px;border-radius:9px;background:linear-gradient(135deg,var(--accent),var(--accent2));display:grid;place-items:center;color:#06070a;font-weight:900}
.tabs{display:flex;gap:4px;flex:1;flex-wrap:nowrap;overflow-x:auto}
.tab{white-space:nowrap;background:none;border:0;color:var(--muted);font:inherit;font-weight:600;padding:8px 14px;border-radius:10px;cursor:pointer}
.tab:hover{color:var(--text);background:var(--card)}
.tab.on{color:var(--text);background:var(--card2);box-shadow:inset 0 -2px 0 var(--accent)}
.ver{color:var(--muted);font-size:13px}
main{max-width:1180px;margin:0 auto;padding:22px 20px 60px}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;align-items:start}
.side{position:sticky;top:82px}
@media(max-width:940px){.grid{grid-template-columns:1fr}.side{position:static;order:-1}.phone{max-width:240px}.side.empty{display:none}.top .in{gap:8px}.tabs{order:3;flex-basis:100%}}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:22px;margin-bottom:18px}
h1{font-size:30px;letter-spacing:-.02em;margin:0 0 4px}
h2{font-size:19px;margin:0 0 14px;letter-spacing:-.01em}
h3{font-size:15px;margin:0 0 8px}
.sub{color:var(--muted);margin:0 0 20px}
.field{margin-bottom:18px}
label,.lab{display:block;font-weight:600;font-size:14px;margin-bottom:6px}
.hint{color:var(--muted);font-size:13px;margin-top:6px}
input,textarea,select{width:100%;background:var(--bg2);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:11px 13px;font:inherit}
textarea{resize:vertical;min-height:92px}
input:focus,textarea:focus,select:focus,button:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:1px;border-color:transparent}
::placeholder{color:#5f6a80}
select option{background:var(--bg2)}
button{font:inherit;cursor:pointer}
button:disabled{opacity:.45;cursor:not-allowed}
.primary{width:100%;border:0;border-radius:14px;padding:14px;font-weight:700;font-size:17px;color:#07080c;background:linear-gradient(135deg,var(--accent),var(--accent2));transition:transform .1s,filter .15s}
.primary:hover:not(:disabled){filter:brightness(1.1)}.primary:active:not(:disabled){transform:scale(.99)}
.ghost{background:var(--card2);color:var(--text);border:1px solid var(--line);border-radius:980px;padding:9px 16px;font-weight:600;font-size:14px;text-decoration:none;display:inline-block}
.ghost:hover:not(:disabled){border-color:var(--accent)}
.mini{background:var(--card2);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:4px 10px;font-size:13px}
.mini:hover:not(:disabled){border-color:var(--accent)}
.mini.danger{background:var(--bad);color:#16060a;border-color:var(--bad)}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.seg{display:flex;gap:6px;flex-wrap:wrap}
.seg button{flex:1;min-width:84px;overflow-wrap:anywhere;background:var(--bg2);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-weight:600;text-align:left}
.seg button small{display:block;color:var(--muted);font-weight:400;font-size:12px;margin-top:1px}
.seg button:hover{border-color:#3a4560}
.seg button.on{border-color:var(--accent);background:rgba(139,108,255,.14);box-shadow:0 0 0 1px var(--accent) inset}
.formats{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}
.fcard{text-align:left;background:var(--bg2);color:var(--text);border:1px solid var(--line);border-radius:14px;padding:12px}
.fcard b{display:block}.fcard span.t{color:var(--muted);font-size:13px}
.fcard.on{border-color:var(--accent);background:rgba(139,108,255,.14);box-shadow:0 0 0 1px var(--accent) inset}
.fcard:hover{border-color:#3a4560}
.beats{display:flex;gap:4px;flex-wrap:wrap;margin-top:8px}
.beat{font-size:11px;padding:2px 8px;border-radius:980px;background:var(--card2);color:var(--muted);border:1px solid var(--line)}
.beatbar{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:16px}
.beatbar .beat{font-size:12px;padding:4px 11px}
.beatbar .beat.hit{color:#07080c;background:linear-gradient(135deg,var(--accent),var(--accent2));border-color:transparent;font-weight:600}
input[type=range]{padding:0;height:6px;border-radius:6px;border:0;appearance:none;-webkit-appearance:none;background:var(--card2)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:22px;height:22px;border-radius:50%;background:#fff;border:3px solid var(--accent);cursor:pointer}
input[type=range]::-moz-range-thumb{width:18px;height:18px;border-radius:50%;background:#fff;border:3px solid var(--accent);cursor:pointer}
.notice{background:rgba(251,191,36,.08);border:1px solid rgba(251,191,36,.3);border-radius:12px;padding:12px 14px;margin-bottom:16px;font-size:14px}
.err{color:var(--bad);white-space:pre-wrap;font-size:14px}
.err:not(:empty){background:rgba(251,113,133,.08);border:1px solid rgba(251,113,133,.3);border-radius:12px;padding:12px 14px;margin-bottom:16px}
#progressBox{position:sticky;top:64px;z-index:15}
.progress{background:var(--card);border:1px solid var(--accent);border-radius:var(--r);padding:16px 18px;margin-bottom:18px;box-shadow:0 8px 30px rgba(0,0,0,.4)}
.steps{list-style:none;margin:0 0 10px;padding:0;display:flex;flex-direction:column;gap:6px;font-size:14px}
.steps li{display:flex;gap:10px;align-items:center;color:var(--muted)}
.steps .dot{width:10px;height:10px;border-radius:50%;background:var(--line)}
.steps li.done{color:var(--text)}.steps li.done .dot{background:var(--ok)}
.steps li.active{color:var(--text);font-weight:600}.steps li.active .dot{background:var(--accent2);animation:pulse 1.2s infinite}
@keyframes pulse{50%{opacity:.3}}
.bar{height:8px;border-radius:8px;background:var(--card2);overflow:hidden}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent),var(--accent2));transition:width .5s}
.msg{font-size:13px;color:var(--muted);margin-top:8px}
.phone{aspect-ratio:9/16;max-width:320px;margin:0 auto;border-radius:28px;background:#000;border:1px solid var(--line);box-shadow:0 20px 60px rgba(0,0,0,.55),0 0 0 6px var(--card);display:grid;place-items:center;text-align:center;color:var(--muted);font-size:14px;padding:20px;overflow:hidden}
.phone video{width:100%;height:100%;object-fit:cover}.phone.has{padding:0}
.meta{margin-top:20px}.meta b{display:block;font-size:16px}.meta p{color:var(--muted);font-size:14px;white-space:pre-wrap}
.post{margin-top:14px;padding-top:14px;border-top:1px solid var(--line)}
.scene{background:var(--bg2);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:14px}
.sh{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}
.sh .tag{font-size:11px;padding:2px 9px;border-radius:980px;background:rgba(139,108,255,.18);color:#c4b5fd;margin-left:8px;font-weight:600}
.acts{display:flex;gap:4px}
.rw{background:var(--card);border:1px dashed var(--line);border-radius:12px;padding:10px;margin-top:6px}
.rw .row{margin-bottom:8px}
.chips{display:flex;flex-direction:column;gap:6px;margin-top:10px}
.chip{text-align:left;background:var(--card2);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:9px 12px;font-size:14px}
.chip small{display:block;color:var(--accent2);font-size:11px;text-transform:uppercase;letter-spacing:.05em}
.chip:hover:not(:disabled){border-color:var(--accent)}
.check{display:flex;gap:8px;align-items:center;font-weight:400;font-size:13px;color:var(--muted)}
.check input{width:auto}
.ai-only,.stock-only{display:none}
#editor.ai .ai-only{display:block}#editor:not(.ai) .stock-only{display:block}#editor.mix .stock-only{display:block}
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px}
.vcard{background:var(--bg2);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.vcard .th{aspect-ratio:9/16;background:#000;cursor:pointer;position:relative}
.vcard video{width:100%;height:100%;object-fit:cover;display:block;pointer-events:none}
.vcard .th:hover{outline:2px solid var(--accent);outline-offset:-2px}
.vcard .t{padding:10px 10px 4px;font-size:13px;font-weight:600;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.vcard .w{padding:0 10px;font-size:12px;color:var(--muted)}
.vcard .d{padding:8px 10px 10px;display:flex;gap:6px}
.vcard .tags{padding:8px 10px 0;display:flex;gap:4px;flex-wrap:wrap}
.vtag{font-size:11px;font-weight:600;border-radius:980px;padding:2px 8px;border:1px solid var(--line);color:var(--muted);background:var(--card2)}
.vtag.whatif{color:#c9b8ff;border-color:rgba(139,108,255,.5)}
.vtag.shop{color:#7ff0d9;border-color:rgba(60,220,190,.5)}
.vtag.clips{color:#ffd9a0;border-color:rgba(255,190,110,.5)}
.vtag.shapes{color:#ffe08a;border-color:rgba(240,180,69,.5)}
.srcs{display:flex;flex-direction:column;gap:8px}
.src{display:flex;align-items:center;gap:10px;background:var(--bg2);border:1px solid var(--line);border-radius:14px;padding:10px 12px;cursor:pointer}
.src.on{border-color:var(--accent2);box-shadow:var(--glow)}
.src .n{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.src small{color:var(--muted)}
.upbar{height:8px;border-radius:8px;background:var(--card2);overflow:hidden;margin-top:10px}.upbar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--accent2),var(--accent))}
.moments{display:flex;flex-direction:column;gap:10px}
.moment{display:grid;grid-template-columns:auto 1fr;gap:10px 12px;background:var(--bg2);border:1px solid var(--line);border-radius:14px;padding:12px}
.moment.on{border-color:var(--accent)}
.moment input[type=checkbox]{width:20px;height:20px;margin-top:6px}
.moment .top{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.score{font-weight:800;color:#05060d;background:var(--ok);border-radius:980px;padding:1px 9px;font-size:12px}
.score.mid{background:var(--warn)}.score.low{background:var(--muted)}
.moment .why{font-size:13px;color:var(--muted);margin-top:4px}
.moment details{font-size:13px;color:var(--muted);margin-top:4px}
.rights{border:1px solid rgba(255,210,63,.45);background:rgba(255,210,63,.07);border-radius:14px;padding:12px 14px;font-size:14px}
.vtag.posted{color:#16060a;background:var(--good,#4ade80);border-color:transparent}
.vtag.sent{color:#ffd88a;border-color:rgba(255,200,90,.5)}
.libtop{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:6px}
.libfilter button{flex:0 0 auto;min-width:0;padding:7px 12px;font-size:13px}
#libFolder{margin:0 0 14px;overflow-wrap:anywhere}
.series{border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:16px;background:var(--bg2)}
.part{display:grid;grid-template-columns:34px 1fr auto;gap:10px;padding:12px 0;border-top:1px solid var(--line);align-items:start}
.part .n{width:30px;height:30px;border-radius:50%;background:var(--card2);display:grid;place-items:center;font-weight:700;font-size:13px}
.part.made .n{background:var(--ok);color:#052e1f}
.part input{margin-bottom:6px;font-weight:600}.part textarea{min-height:60px;font-size:14px}
@media(max-width:560px){.part{grid-template-columns:30px 1fr}.part .pa{grid-column:1/-1;display:flex;gap:6px;flex-wrap:wrap}}
.pa{display:flex;flex-direction:column;gap:6px}
details>summary{cursor:pointer;font-weight:600}
.panel[hidden],[hidden]{display:none!important}
.about{display:grid;gap:10px;color:var(--muted);font-size:14px}
footer{color:var(--muted);font-size:13px;text-align:center;padding:10px 20px 40px}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
.grid.solo{grid-template-columns:minmax(0,760px)}
/* ---------------------------------------------------------------- futuristic theme */
body{font-family:"Space Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
background:
 radial-gradient(1000px 600px at 90% -10%,rgba(168,85,247,.22),transparent 60%),
 radial-gradient(800px 500px at -10% 10%,rgba(34,228,255,.14),transparent 60%),
 radial-gradient(900px 600px at 50% 120%,rgba(255,62,207,.12),transparent 60%),var(--bg);background-attachment:fixed}
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.5;
background-image:linear-gradient(rgba(120,150,255,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(120,150,255,.06) 1px,transparent 1px);
background-size:44px 44px;mask-image:radial-gradient(ellipse at 50% 0%,#000 30%,transparent 75%)}
header.top,main,footer{position:relative;z-index:1}
header.top{background:rgba(4,5,11,.72);border-bottom:1px solid var(--line);box-shadow:0 1px 0 rgba(34,228,255,.08)}
.brand{font-family:Orbitron,"Space Grotesk",sans-serif;letter-spacing:.06em;font-size:16px;text-transform:uppercase}
.brand small{display:block;font:500 10px/1 "Space Grotesk",sans-serif;letter-spacing:.3em;color:var(--accent2);margin-top:3px}
.logo{border-radius:10px;background:conic-gradient(from 210deg,var(--accent2),var(--accent),var(--pink),var(--accent2));box-shadow:0 0 18px rgba(34,228,255,.45);font-family:Orbitron,sans-serif}
.tab{border-radius:980px;letter-spacing:.02em}
.tab.on{background:linear-gradient(135deg,rgba(34,228,255,.16),rgba(168,85,247,.2));box-shadow:inset 0 0 0 1px rgba(34,228,255,.45),0 0 18px rgba(34,228,255,.15);color:#fff}
h1{font-family:Orbitron,"Space Grotesk",sans-serif;font-weight:800;letter-spacing:.01em;font-size:30px;
background:linear-gradient(90deg,#fff 0%,#bdf6ff 40%,var(--accent2) 70%,var(--pink) 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
h2,h3{letter-spacing:.01em}
.card{background:linear-gradient(180deg,rgba(255,255,255,.035),rgba(255,255,255,0) 40%),var(--card);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
border:1px solid var(--line);box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 20px 50px rgba(0,0,0,.35)}
input,textarea,select{background:var(--bg2);border-color:var(--line)}
input:focus,textarea:focus,select:focus{outline:none;border-color:var(--accent2);box-shadow:var(--glow)}
.primary{background:linear-gradient(110deg,var(--accent2),var(--accent) 55%,var(--pink));color:#05060d;text-transform:uppercase;letter-spacing:.12em;font-size:15px;
box-shadow:0 0 28px rgba(34,228,255,.25),0 0 50px rgba(255,62,207,.15)}
.primary:hover:not(:disabled){filter:brightness(1.12);box-shadow:0 0 34px rgba(34,228,255,.4),0 0 60px rgba(255,62,207,.25)}
.ghost,.mini{background:rgba(28,36,72,.45)}
.ghost:hover:not(:disabled),.mini:hover:not(:disabled){border-color:var(--accent2);box-shadow:var(--glow)}
.seg button,.fcard{background:var(--bg2)}
.seg button.on,.fcard.on{border-color:var(--accent2);background:linear-gradient(135deg,rgba(34,228,255,.14),rgba(168,85,247,.16));box-shadow:var(--glow)}
.beatbar .beat.hit,.bar i{background:linear-gradient(90deg,var(--accent2),var(--accent),var(--pink))}
.progress{border-color:rgba(34,228,255,.5);box-shadow:var(--glow),0 8px 30px rgba(0,0,0,.4);background:var(--card);backdrop-filter:blur(16px)}
.phone{box-shadow:0 0 0 1px rgba(34,228,255,.3),0 0 40px rgba(34,228,255,.15),0 20px 60px rgba(0,0,0,.6)}
.grid.wide{grid-template-columns:minmax(0,1fr)}
.creator{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.creator .face{width:56px;height:56px;border-radius:50%;object-fit:cover;border:2px solid var(--accent2);box-shadow:var(--glow);background:var(--bg2);display:grid;place-items:center;font-size:24px;overflow:hidden}
.creator .face img{width:100%;height:100%;object-fit:cover}
.creator label.ghost{cursor:pointer;margin:0;font-weight:600}
.creator input[type=file]{display:none}
.ugcsel{width:auto;padding:6px 10px}
.upd{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:50;display:flex;gap:12px;align-items:center;max-width:calc(100% - 32px);
padding:12px 16px;border-radius:14px;background:rgba(10,14,32,.92);border:1px solid rgba(34,228,255,.5);box-shadow:var(--glow),0 12px 40px rgba(0,0,0,.5);backdrop-filter:blur(14px);font-size:14px}
.upd .spin{width:16px;height:16px;border-radius:50%;border:2px solid rgba(34,228,255,.25);border-top-color:var(--accent2);animation:spin 1s linear infinite;flex:none}
@keyframes spin{to{transform:rotate(360deg)}}

/* ---------------------------------------------------------------- agent town */
.townbar{display:flex;align-items:center;gap:14px;padding:14px 18px;margin-bottom:18px;border-radius:var(--r);border:1px solid var(--line);
background:linear-gradient(90deg,rgba(34,228,255,.08),rgba(168,85,247,.08),rgba(255,62,207,.06));backdrop-filter:blur(12px)}
.townbar .pulse{width:12px;height:12px;border-radius:50%;background:var(--muted);flex:none}
.townbar.on .pulse{background:var(--ok);box-shadow:0 0 0 0 rgba(61,245,167,.6);animation:ping 1.6s infinite}
@keyframes ping{70%{box-shadow:0 0 0 12px rgba(61,245,167,0)}100%{box-shadow:0 0 0 0 rgba(61,245,167,0)}}
.townbar .txt{flex:1;min-width:0;font-size:14px}.townbar .txt b{font-weight:600}
.townbar .bar{width:160px;flex:none}
body.townwide main,body.townwide .top .in{max-width:min(1800px,100%)}
.city{display:flex;gap:18px;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x proximity;padding-bottom:12px;
scrollbar-width:thin;scrollbar-color:var(--accent2) rgba(120,150,255,.12);-webkit-overflow-scrolling:touch}
.city::-webkit-scrollbar{height:10px}.city::-webkit-scrollbar-track{background:rgba(120,150,255,.10);border-radius:10px}
.city::-webkit-scrollbar-thumb{background:linear-gradient(90deg,var(--accent2),var(--pink));border-radius:10px}
.city>.district{flex:0 0 max(740px,calc(50% - 9px));scroll-snap-align:start}
@media(max-width:900px){.city>.district{flex-basis:700px}}
.cityhint{display:none;align-items:center;justify-content:space-between;gap:10px;margin:0 0 8px;font-size:12px;color:var(--muted)}
.cityhint.on{display:flex}
.cityhint .row{gap:6px}
.district{--c:var(--accent2);position:relative;border-radius:22px;border:1px solid var(--line);background:var(--card);backdrop-filter:blur(16px);overflow:hidden}
.district.shop{--c:var(--pink)}
.district::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;pointer-events:none;
background:linear-gradient(140deg,color-mix(in srgb,var(--c) 70%,transparent),transparent 40%,transparent 60%,color-mix(in srgb,var(--c) 40%,transparent));
-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.dhead{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;padding:18px 20px 6px}
.dhead h2{margin:0;font-family:Orbitron,sans-serif;font-size:17px;letter-spacing:.04em;color:#fff;text-shadow:0 0 18px color-mix(in srgb,var(--c) 70%,transparent)}
.dhead .t{color:var(--muted);font-size:13px}
.count{font-size:12px;color:var(--muted);text-align:right;white-space:nowrap}
.count b{display:block;font:700 24px/1.1 "Space Grotesk",sans-serif;color:var(--c);text-shadow:0 0 14px var(--c)}
.switch{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:600;cursor:pointer;user-select:none;margin-top:8px}
.switch input{appearance:none;-webkit-appearance:none;width:42px;height:24px;border-radius:24px;background:rgba(120,150,255,.18);position:relative;cursor:pointer;padding:0;border:1px solid var(--line);transition:.2s}
.switch input::after{content:"";position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:#cfd6f5;transition:.2s}
.switch input:checked{background:var(--c);box-shadow:0 0 14px var(--c)}
.switch input:checked::after{left:20px;background:#fff}
.plot{position:relative;margin:8px 14px 14px;aspect-ratio:16/10;border-radius:16px;overflow:hidden;
background:radial-gradient(ellipse at 50% 120%,color-mix(in srgb,var(--c) 22%,transparent),transparent 65%),linear-gradient(180deg,rgba(4,6,16,.9),rgba(8,12,30,.9))}
.plot .floor{position:absolute;left:-30%;right:-30%;bottom:-10%;height:75%;transform:perspective(420px) rotateX(62deg);transform-origin:bottom;
background-image:linear-gradient(color-mix(in srgb,var(--c) 30%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--c) 30%,transparent) 1px,transparent 1px);
background-size:38px 38px;animation:floor 6s linear infinite;mask-image:linear-gradient(transparent,#000 40%)}
@keyframes floor{to{background-position:0 38px}}
.plot .sky{position:absolute;inset:0 0 45% 0;background:
 linear-gradient(transparent 85%,color-mix(in srgb,var(--c) 18%,transparent)),
 repeating-linear-gradient(90deg,transparent 0 22px,rgba(255,255,255,.035) 22px 24px)}
.skyline{position:absolute;left:0;right:0;top:12%;height:34%;display:flex;align-items:flex-end;gap:3px;padding:0 6px;opacity:.55}
.skyline i{flex:1;background:linear-gradient(180deg,color-mix(in srgb,var(--c) 35%,#0b1030),#0a0e24);border-top:1px solid color-mix(in srgb,var(--c) 60%,transparent);
background-image:radial-gradient(circle,rgba(255,255,255,.5) 1px,transparent 1.5px);background-size:7px 9px}
.plot svg.route{position:absolute;inset:0;width:100%;height:100%}
.route path{fill:none;stroke:color-mix(in srgb,var(--c) 45%,transparent);stroke-width:.6;stroke-dasharray:1.6 1.4}
.district.busy .route path{stroke:var(--c);animation:flow 1s linear infinite;filter:drop-shadow(0 0 1.5px var(--c))}
@keyframes flow{to{stroke-dashoffset:-3}}
.station{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:3px;width:17%}
.handle{font-size:12px;color:var(--c);font-weight:600;margin-top:2px}
.stats{display:flex;gap:14px;margin-top:6px;font-size:12px;color:var(--muted)}.stats b{color:#fff;font-size:14px}
.plan{border:1px solid var(--line);border-radius:12px;background:var(--bg2);margin-bottom:6px}
.plan summary{display:flex;gap:8px;align-items:center;padding:8px 10px;font-weight:500;font-size:13px;list-style:none}
.plan summary::-webkit-details-marker{display:none}
.plan summary>span:first-child{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chipx{font-size:10px;letter-spacing:.08em;text-transform:uppercase;padding:2px 7px;border-radius:980px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.chipx.posted{color:#05060d;background:var(--ok);border-color:var(--ok)}
.chipx.time{color:var(--c);border-color:color-mix(in srgb,var(--c) 50%,transparent)}
.chipx.sent{color:#05060d;background:var(--warn);border-color:var(--warn)}
.tt{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.tt a.ghost{padding:6px 12px;font-size:13px}.tt b{color:#fff}
.plan .pb{padding:0 10px 10px;display:grid;gap:8px;font-size:13px}
.plan .pin{background:rgba(255,255,255,.04);border-left:2px solid var(--c);padding:6px 9px;border-radius:6px}
.plan .row input{width:96px;padding:6px 9px}
.bldg{width:46px;height:46px;border-radius:12px;display:grid;place-items:center;font-size:20px;
background:linear-gradient(160deg,rgba(255,255,255,.12),rgba(255,255,255,.02));border:1px solid color-mix(in srgb,var(--c) 45%,transparent);
box-shadow:inset 0 0 14px color-mix(in srgb,var(--c) 25%,transparent);transition:.3s;backdrop-filter:blur(4px)}
.station .lbl{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);text-align:center}
.station.working .bldg{border-color:var(--c);box-shadow:0 0 22px var(--c),inset 0 0 18px color-mix(in srgb,var(--c) 45%,transparent);transform:translateY(-3px) scale(1.06)}
.station.working .lbl{color:#fff}
.agent{position:absolute;transform:translate(-50%,0);display:flex;flex-direction:column;align-items:center;transition:left 1.4s cubic-bezier(.4,.1,.2,1),top 1.4s cubic-bezier(.4,.1,.2,1);z-index:2}
.agent svg{width:30px;height:34px;filter:drop-shadow(0 0 6px color-mix(in srgb,var(--c) 70%,transparent))}
.agent.idle svg{animation:bob 2.6s ease-in-out infinite;opacity:.8}
.agent.ready svg{animation:bob 1.6s ease-in-out infinite}
.agent.working svg{animation:work .5s ease-in-out infinite alternate}
@keyframes bob{50%{transform:translateY(-4px)}}
@keyframes work{to{transform:translateY(-3px) rotate(4deg)}}
.agent .nm{font-size:10px;font-weight:700;color:#fff;background:rgba(4,6,16,.7);border:1px solid var(--line);padding:0 6px;border-radius:6px;margin-top:1px}
.bubble{position:absolute;bottom:calc(100% + 6px);left:50%;transform:translateX(-50%);width:max-content;max-width:180px;font-size:11px;line-height:1.3;
background:rgba(255,255,255,.95);color:#0a0d1c;padding:6px 9px;border-radius:10px;box-shadow:0 0 18px color-mix(in srgb,var(--c) 70%,transparent);z-index:3}
.bubble::after{content:"";position:absolute;top:100%;left:50%;margin-left:-5px;border:5px solid transparent;border-top-color:rgba(255,255,255,.95)}
.dbody{padding:0 20px 18px;display:grid;gap:12px}
.dbody .lab{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.queue{display:flex;flex-direction:column;gap:6px}
.qi{display:flex;align-items:center;gap:8px;font-size:13px;padding:7px 10px;border-radius:10px;background:var(--bg2);border:1px solid var(--line)}
.qi span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.qi em{font-style:normal;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--c)}
.qi button{background:none;border:0;color:var(--muted);padding:0 2px}
.order{display:flex;gap:8px;flex-wrap:wrap}.order input,.order select{flex:1;min-width:140px;padding:9px 12px}
.order .ghost{flex:none}
.made a{display:block;font-size:13px;padding:5px 0;color:var(--text);text-decoration:none;border-bottom:1px dashed var(--line)}
.made a:hover{color:var(--c)}
.dset{display:flex;gap:10px;flex-wrap:wrap;align-items:center;font-size:13px;color:var(--muted)}
.dset input{width:auto;padding:6px 10px}.dset input[type=number]{width:70px}
.feed{max-height:340px;overflow:auto;display:flex;flex-direction:column;gap:2px}
.fe{display:grid;grid-template-columns:56px 10px 1fr;gap:10px;align-items:baseline;font-size:13px;padding:6px 4px;border-bottom:1px solid rgba(120,150,255,.07)}
.fe time{color:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}
.fe i{width:8px;height:8px;border-radius:50%;background:var(--accent2);box-shadow:0 0 8px var(--accent2)}
.fe.shop i{background:var(--pink);box-shadow:0 0 8px var(--pink)}
.fe a{color:var(--accent2);cursor:pointer}
.thumbs{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.thumbs img{width:72px;height:72px;object-fit:cover;border-radius:10px;border:1px solid var(--line);background:#fff}
.prods{display:flex;gap:8px;flex-wrap:wrap}
.prod{display:flex;align-items:center;gap:6px;background:var(--bg2);border:1px solid var(--line);border-radius:980px;padding:4px 6px 4px 12px;font-size:14px}
.prod.on{border-color:var(--accent)}
.prod button{background:none;border:0;color:var(--text);font:inherit;padding:2px}
</style>
</head>
<body>
<header class="top"><div class="in">
  <div class="brand"><span class="logo">S</span><span>Shorts Maker<small>Agent Town</small></span></div>
  <nav class="tabs" role="tablist">
    <button class="tab on" data-tab="town" role="tab">Agent Town</button>
    <button class="tab" data-tab="create" role="tab">Create</button>
    <button class="tab" data-tab="shop" role="tab">TikTok Shop</button>
    <button class="tab" data-tab="clips" role="tab">Clip Studio</button>
    <button class="tab" data-tab="shapes" role="tab">Shape Drops</button>
    <button class="tab" data-tab="series" role="tab">Series</button>
    <button class="tab" data-tab="library" role="tab">Library</button>
    <button class="tab" data-tab="settings" role="tab">Settings</button>
  </nav>
  <span class="ver" id="ver"></span>
</div></header>

<main>
<div id="progressBox"><div class="progress" id="progress" hidden>
  <ul class="steps" id="steps"></ul>
  <div class="bar"><i id="fill"></i></div>
  <div class="msg" id="msg"></div>
</div></div>
<div id="error" class="err" role="alert"></div>

<div class="grid">
<div class="main">

<!-- ======================= AGENT TOWN ======================= -->
<section class="panel" id="tab-town" hidden>
  <h1>Agent Town</h1>
  <p class="sub">Each district has its own crew of AI agents. Switch on autopilot and they find ideas, write, voice, edit and caption videos on their own, a few a day.</p>
  <div class="townbar" id="townbar"><span class="pulse"></span><div class="txt" id="townTxt">The town is quiet.</div><div class="bar"><i id="townFill"></i></div></div>
  <div class="cityhint" id="cityHint"><span>Scroll sideways to see the whole town</span>
    <span class="row"><button class="mini" type="button" id="cityL" aria-label="Scroll town left">◀</button><button class="mini" type="button" id="cityR" aria-label="Scroll town right">▶</button></span></div>
  <div class="city" id="city"></div>
  <div class="card" style="margin-top:18px">
    <h2>Town activity</h2>
    <div class="feed" id="feed"><div class="hint">Nothing has happened yet. Switch on autopilot in a district, or order a video.</div></div>
    <div class="hint" style="margin-top:10px">Agents use the picture and voice choices from the Create tab and Settings. Only one video is made at a time, so the districts take turns. Everything runs on your computer for free.</div>
  </div>
</section>

<!-- ======================= CREATE ======================= -->
<section class="panel" id="tab-create" hidden>
  <h1>Tell a story in 60 seconds</h1>
  <p class="sub">Type an idea. Pick how it should be told. Get a finished vertical video with a voice, pictures and captions.</p>

  <div class="card">
    <div id="keyNotice" class="notice" hidden>
      Stock footage needs a free Pixabay key. Open <b>Settings</b> and paste it in. Or switch to AI pictures below.
    </div>
    <div class="field">
      <label for="idea">What is the video about?</label>
      <textarea id="idea" placeholder="e.g. The Antikythera mechanism: a 2,000-year-old computer found in a shipwreck"></textarea>
    </div>

    <div class="field">
      <span class="lab">Story format</span>
      <div class="formats" id="formats"></div>
      <select id="sformat" hidden></select>
    </div>
    <div class="field">
      <span class="lab">Narrator tone</span>
      <div class="seg" id="toneSeg" data-for="tone"></div>
      <select id="tone" hidden></select>
    </div>
    <div class="field">
      <span class="lab">How should it end?</span>
      <div class="seg" id="endSeg" data-for="ending"></div>
      <select id="ending" hidden></select>
    </div>
    <div class="field">
      <details id="bibleBox">
        <summary>Story world (optional): keep every picture looking like one story</summary>
        <textarea id="bible" style="margin-top:10px" maxlength="400" placeholder="e.g. Ancient Egypt at golden hour, warm sandstone, torchlight, dusty air, cinematic"></textarea>
        <div class="hint">Used for every picture, so the whole video (or series) feels like one world.</div>
      </details>
    </div>

    <div class="field">
      <label for="style">Extra direction (optional)</label>
      <input id="style" placeholder="e.g. keep it simple enough for a 10 year old">
    </div>
    <div class="field">
      <label for="length">Length <span id="lengthVal" style="font-weight:600">45 seconds</span></label>
      <input type="range" id="length" min="30" max="90" step="5" value="45">
      <div class="hint" id="lengthHint"></div>
      <div class="hint">TikTok pays creators on videos over 60 seconds.</div>
    </div>
    <div class="field">
      <span class="lab">Intro button</span>
      <div class="seg" data-for="intro">
        <button type="button" data-v="none">None<small>No button</small></button>
        <button type="button" data-v="subscribe">Subscribe<small>YouTube style</small></button>
        <button type="button" data-v="follow">Follow<small>TikTok style</small></button>
        <button type="button" data-v="both">Both<small>One after the other</small></button>
      </div>
      <select id="intro" hidden><option value="none">None</option><option value="subscribe">Subscribe</option><option value="follow">Follow</option><option value="both">Both</option></select>
    </div>
    <div class="field">
      <span class="lab">Pictures</span>
      <div class="seg" data-for="mode">
        <button type="button" data-v="stock">Stock footage<small>Real clips and photos</small></button>
        <button type="button" data-v="ai_images">AI pictures<small>Painted on your computer</small></button>
        <button type="button" data-v="mix">Mix<small>Real clips and AI, alternating</small></button>
      </div>
      <select id="mode" hidden><option value="stock">Stock</option><option value="ai_images">AI</option><option value="mix">Mix</option></select>
      <div class="hint" id="modeHint"></div>
    </div>
    <div class="field" id="qualityField" hidden>
      <span class="lab">AI picture detail</span>
      <div class="seg" data-for="quality">
        <button type="button" data-v="fast">Fast<small>Quickest, a bit softer</small></button>
        <button type="button" data-v="standard">Standard<small>Balanced</small></button>
        <button type="button" data-v="high">High<small>Sharpest, slowest</small></button>
      </div>
      <select id="quality" hidden><option value="fast">Fast</option><option value="standard">Standard</option><option value="high">High</option></select>
    </div>
    <div id="aiSetup" class="notice" hidden>
      AI pictures need a one-time download (about 7 GB) of open-source software and models.
      Keep this window open while it downloads. If it stops, click the button again and it continues.
      <div style="margin-top:10px"><button class="ghost" id="setupBtn">Set up AI pictures</button></div>
    </div>
    <div class="field" id="styleField" hidden>
      <label for="imgstyle">Look of the AI pictures</label>
      <select id="imgstyle"></select>
      <div class="hint">Auto lets the script pick a look that fits the idea.</div>
    </div>
    <div class="field">
      <span class="lab">How do you want to make it?</span>
      <div class="seg" data-for="flow">
        <button type="button" data-v="quick">Quick create<small>Just a prompt</small></button>
        <button type="button" data-v="project">Custom project<small>Edit and rewrite scenes first</small></button>
      </div>
      <select id="flow" hidden><option value="quick">Quick</option><option value="project">Project</option></select>
      <div class="hint" id="flowHint"></div>
    </div>
    <button id="go" class="primary">Make my video</button>
    <div id="resumeBox" class="notice" hidden style="margin-top:16px"></div>
  </div>

  <div class="card" id="editor" hidden>
    <h2>Your project</h2>
    <div class="beatbar" id="beatbar"></div>
    <div class="field"><label for="ptitle">Title</label><input id="ptitle"></div>
    <div class="field"><label for="pdesc">Description</label><textarea id="pdesc" style="min-height:70px"></textarea></div>
    <span class="lab">Scenes</span>
    <div id="scenes"></div>
    <button class="ghost needs-idle" id="addScene">+ Add scene</button>
    <div class="hint" id="projLen" style="margin:14px 0"></div>
    <button id="makeProject" class="primary needs-idle">Make video from this project</button>
  </div>
</section>

<!-- ======================= TIKTOK SHOP ======================= -->
<section class="panel" id="tab-shop" hidden>
  <h1>TikTok Shop videos</h1>
  <p class="sub">Add a product once. Get several different sales videos for it, each with a caption and hashtags ready to paste.</p>
  <div class="card" id="prodCard" hidden>
    <span class="lab">Your products</span>
    <div class="prods" id="prods"></div>
  </div>
  <div class="card">
    <div class="field"><label for="pname">Product name</label>
      <input id="pname" maxlength="120" placeholder="e.g. Portable mini blender, USB rechargeable"></div>
    <div class="field"><label for="pfeat">Features (one per line)</label>
      <textarea id="pfeat" placeholder="Blends smoothies in 30 seconds&#10;Charges with USB-C&#10;Fits in a cup holder&#10;Rinses clean in seconds"></textarea>
      <div class="hint">Copy these from the product listing. The script only uses what you put here, so it never makes things up.</div></div>
    <div class="row" style="gap:12px;align-items:flex-start">
      <div class="field" style="flex:1;min-width:160px"><label for="pprice">Price (optional)</label><input id="pprice" maxlength="40" placeholder="e.g. $24.99"></div>
      <div class="field" style="flex:2;min-width:200px"><label for="paud">Who it's for (optional)</label><input id="paud" maxlength="160" placeholder="e.g. gym-goers and busy commuters"></div>
    </div>
    <div class="field"><label for="plink">Product link (optional)</label><input id="plink" maxlength="300" placeholder="Your TikTok Shop or affiliate link"></div>
    <div class="field"><label for="pphotos">Product photos (up to 6)</label>
      <input id="pphotos" type="file" accept="image/*" multiple>
      <div class="hint">Shown in the hook, every other scene and the ending. Stock clips (or AI pictures) fill the rest, using your choice on the Create tab.</div>
      <div class="thumbs" id="pthumbs"></div></div>
    <div class="field"><span class="lab">Video style</span><div class="formats" id="shopFormats"></div><select id="shopFormat" hidden></select></div>
    <div class="field"><span class="lab">AI creator hook</span>
      <div class="seg" data-for="shopUgc">
        <button type="button" data-v="off">Off<small>Product photos and clips</small></button>
        <button type="button" data-v="free">Free creator<small>Your creator photo talks</small></button>
        <button type="button" data-v="higgsfield">Higgsfield<small>Real AI creator video, uses credits</small></button>
      </div>
      <select id="shopUgc" hidden><option value="off">Off</option><option value="free">Free</option><option value="higgsfield">Higgsfield</option></select>
      <div id="shopCreator" style="margin-top:10px"></div>
      <div class="hint">The first scene shows a creator talking to the camera, the way top UGC videos open. Use a photo of a face you have the rights to (yourself, or an AI-made person), looking at the camera.</div>
    </div>
    <div class="field"><span class="lab">How should it end?</span><div class="seg" id="ctaSeg" data-for="shopCta"></div><select id="shopCta" hidden></select></div>
    <div class="field"><span class="lab">How many videos?</span>
      <div class="seg" data-for="shopCount">
        <button type="button" data-v="1">1<small>The style above</small></button>
        <button type="button" data-v="3">3<small>Different styles</small></button>
        <button type="button" data-v="6">6<small>A week of posts</small></button>
      </div>
      <select id="shopCount" hidden><option>1</option><option selected>3</option><option>6</option></select></div>
    <div class="field">
      <label for="plength">Length <span id="plengthVal" style="font-weight:600">30 seconds</span></label>
      <input type="range" id="plength" min="30" max="60" step="5" value="30">
      <div class="hint">Product videos work best short: 30 to 45 seconds.</div>
    </div>
    <button class="primary needs-idle" id="shopGo">Make my product videos</button>
    <div id="shopDone" class="notice" hidden style="margin-top:16px"></div>
    <div class="hint" style="margin-top:12px">When you post: turn on TikTok's <b>AI-generated content</b> label, and add the product through TikTok Shop (or turn on the paid partnership label) if you earn from it. Read every script so it matches the listing.</div>
  </div>
</section>

<!-- ======================= CLIP STUDIO ======================= -->
<section class="panel" id="tab-clips" hidden>
  <h1>Clip Studio</h1>
  <p class="sub">Drop in a long video (a podcast, a stream, a vlog). The AI listens to it, finds the moments most likely to do well, and cuts each one into a vertical TikTok clip with captions and a hook title. Free, and it all runs on your computer.</p>
  <div class="card" id="clipSetup" hidden>
    <h2>One-time setup</h2>
    <p class="hint" style="margin-top:0">Clip Studio needs two free add-ons: one that writes down what's said, and one that finds faces so the clip follows the speaker. About 200 MB.</p>
    <button class="ghost needs-idle" id="clipSetupBtn" type="button">Set up Clip Studio</button>
  </div>
  <div class="rights">
    <b>Only clip videos you're allowed to use.</b> Your own videos, footage you paid for, or a creator who said yes (many creators run clipping programs that pay clippers). Reposting someone else's video without permission can get your posts removed and your account banned before it reaches 1K.
  </div>
  <div class="card" style="margin-top:18px">
    <h2>1. Your long video</h2>
    <div class="field"><input id="clipFile" type="file" accept="video/*,.mkv">
      <div class="hint">MP4, MOV, MKV or WEBM. Long is fine (it's copied into Shorts Maker, so give big files a minute).</div>
      <div class="upbar" id="clipUpBar" hidden><i id="clipUpFill"></i></div>
      <div class="hint" id="clipUpMsg"></div></div>
    <div class="field"><label for="clipLink">Or paste a link</label>
      <div class="row"><div style="flex:1;min-width:220px"><input id="clipLink" maxlength="2000" placeholder="Google Drive, Dropbox, or a link to an .mp4 file"></div>
        <button class="ghost needs-idle" id="clipLinkGo" type="button">Add from link</button></div>
      <div class="hint">Works with Google Drive and Dropbox share links (set sharing to "Anyone with the link") and links that go straight to a video file. YouTube, TikTok, Instagram and other app links don't work, because saving videos from those apps breaks their rules. For your own videos there, download them from the app and add the file.</div></div>
    <label class="check" style="margin-bottom:14px"><input type="checkbox" id="clipRights"> I made this video, or I have permission to clip it.</label>
    <div class="srcs" id="clipSources"></div>
  </div>
  <div class="card" id="clipFindCard" hidden>
    <h2>2. Find the best moments</h2>
    <div class="field"><span class="lab">How many clips?</span>
      <div class="seg" data-for="clipCount">
        <button type="button" data-v="3">3</button><button type="button" data-v="5">5</button><button type="button" data-v="8">8</button><button type="button" data-v="12">12</button>
      </div>
      <select id="clipCount" hidden><option>3</option><option selected>5</option><option>8</option><option>12</option></select></div>
    <div class="field"><span class="lab">Clip length</span>
      <div class="seg" data-for="clipLength">
        <button type="button" data-v="short">Short<small>15-30 seconds</small></button>
        <button type="button" data-v="medium">Medium<small>25-60 seconds</small></button>
        <button type="button" data-v="long">Long<small>45-90 seconds</small></button>
      </div>
      <select id="clipLength" hidden><option value="short">short</option><option value="medium" selected>medium</option><option value="long">long</option></select></div>
    <div class="field"><span class="lab">Listening</span>
      <div class="seg" data-for="clipQuality">
        <button type="button" data-v="fast">Fast<small>Good for clear talking</small></button>
        <button type="button" data-v="better">More accurate<small>About 3x slower</small></button>
      </div>
      <select id="clipQuality" hidden><option value="fast" selected>fast</option><option value="better">better</option></select>
      <div class="hint">An hour of video takes roughly 5 to 15 minutes to write down on a normal computer. It's only done once per video.</div></div>
    <button class="primary needs-idle" id="clipFind" type="button">Find the best moments</button>
  </div>
  <div class="card" id="clipMomentsCard" hidden>
    <h2>3. Pick your clips</h2>
    <p class="hint" style="margin-top:0">Best first. Tick the ones to make; you can change any hook title.</p>
    <div class="moments" id="clipMoments"></div>
    <div class="field" style="margin-top:18px"><span class="lab">Framing</span>
      <div class="seg" data-for="clipLayout">
        <button type="button" data-v="auto">Auto<small>Follow the face, or fit the picture</small></button>
        <button type="button" data-v="face">Follow the face<small>Fills the screen</small></button>
        <button type="button" data-v="center">Center<small>Crops the middle</small></button>
        <button type="button" data-v="fit">Whole picture<small>Blurred background</small></button>
      </div>
      <select id="clipLayout" hidden><option value="auto" selected>auto</option><option value="face">face</option><option value="center">center</option><option value="fit">fit</option></select></div>
    <div class="row" style="gap:18px;margin-bottom:16px">
      <label class="check"><input type="checkbox" id="clipCaptions" checked> Word-by-word captions</label>
      <label class="check"><input type="checkbox" id="clipTitle" checked> Hook title on top (first 4 seconds)</label>
    </div>
    <div class="field"><label for="clipSend">Then</label>
      <select id="clipSend"><option value="">Just save them to my Library</option></select>
      <div class="hint">Pick a district and its Publisher schedules each clip at the next posting time and sends it to that district's TikTok drafts (if connected), like the agents' own videos.</div></div>
    <button class="primary needs-idle" id="clipMake" type="button">Make my clips</button>
    <div id="clipDone" class="notice" hidden style="margin-top:16px"></div>
  </div>
</section>

<!-- ======================= SHAPE DROPS ======================= -->
<section class="panel" id="tab-shapes" hidden>
  <h1>Shape Drops</h1>
  <p class="sub">Satisfying 3D videos in bulk: gold wire nets with 4, 16, 64, 256 and 1024 faces drop one after another onto a shape, drape over it with real cloth physics and slide off. Every video gets its own shape, colours, camera angle and slide direction. Free, made on your computer with Blender.</p>
  <div class="card" id="shapeSetup" hidden>
    <h2>One-time setup</h2>
    <p class="hint" style="margin-top:0">Shape Drops uses Blender, the free 3D app. If you already have Blender installed, click Check again. Otherwise click Set up and Shorts Maker downloads Blender's 3D engine (about 400 MB). If that doesn't work on your computer, install Blender from <a href="https://www.blender.org/download/" target="_blank" rel="noopener">blender.org</a> and click Check again.</p>
    <div class="row" style="gap:10px"><button class="ghost needs-idle" id="shapeSetupBtn" type="button">Set up Shape Drops</button>
      <button class="ghost" id="shapeCheckBtn" type="button">Check again</button></div>
  </div>
  <div class="card" style="margin-top:18px">
    <h2>Make a batch</h2>
    <div class="field"><span class="lab">How many videos?</span>
      <div class="seg" data-for="shapeCount">
        <button type="button" data-v="1">1</button><button type="button" data-v="3">3</button><button type="button" data-v="5">5</button><button type="button" data-v="10">10</button>
      </div>
      <select id="shapeCount" hidden><option>1</option><option selected>3</option><option>5</option><option>10</option></select></div>
    <div class="field"><span class="lab">Shapes</span>
      <div class="hint" style="margin-top:0">Each video in the batch gets a different shape from the ones you tick.</div>
      <div class="row" id="shapeShapes" style="gap:8px 18px;flex-wrap:wrap;margin-top:8px"></div></div>
    <div class="field"><span class="lab">Colours</span>
      <div class="row" id="shapePalettes" style="gap:8px 18px;flex-wrap:wrap;margin-top:8px"></div></div>
    <div class="field"><label for="shapeQuality">Quality</label><select id="shapeQuality"></select>
      <div class="hint">With a graphics card a Full HD video takes about 5 to 20 minutes. Without one it can take a few hours, so start a batch before bed. Try one quick draft first.</div></div>
    <div class="field"><label for="shapeSend">Then</label>
      <select id="shapeSend"><option value="">Just save them to my Library</option></select>
      <div class="hint">Pick a district and its Publisher schedules each video at the next posting time and sends it to TikTok drafts (if connected).</div></div>
    <div class="notice" style="margin-bottom:14px">The videos are silent. Add a trending sound in TikTok when you post. Post 1 to 3 a day, not all at once: lots of near-identical posts in a row can get flagged as unoriginal.</div>
    <button class="primary needs-idle" id="shapeMake" type="button">Make my videos</button>
    <div id="shapeDone" class="notice" hidden style="margin-top:16px"></div>
  </div>
</section>

<!-- ======================= SERIES ======================= -->
<section class="panel" id="tab-series" hidden>
  <h1>Multi-part series</h1>
  <p class="sub">Plan a story across several videos. Each part recaps the last one and teases the next, so people follow for the rest.</p>
  <div class="card">
    <div class="field"><label for="stopic">What is the series about?</label>
      <textarea id="stopic" placeholder="e.g. The greatest unsolved mysteries of ancient Egypt"></textarea></div>
    <div class="field"><span class="lab">Number of parts</span>
      <div class="seg" data-for="sparts">
        <button type="button" data-v="3">3</button><button type="button" data-v="4">4</button>
        <button type="button" data-v="5">5</button><button type="button" data-v="6">6</button>
      </div>
      <select id="sparts" hidden><option>3</option><option selected>4</option><option>5</option><option>6</option></select></div>
    <div class="field"><label for="sformat2">Story format</label><select id="sformat2"></select></div>
    <div class="field"><label for="stone">Narrator tone</label><select id="stone"></select></div>
    <div class="field"><label for="sbible">Story world (optional)</label>
      <textarea id="sbible" style="min-height:70px" maxlength="400" placeholder="A look that stays the same in every part"></textarea></div>
    <div class="field"><span class="lab">Pictures for the parts</span>
      <div class="seg" data-for="smode">
        <button type="button" data-v="stock">Stock footage<small>Real clips and photos</small></button>
        <button type="button" data-v="ai_images">AI pictures<small>Painted on your computer</small></button>
        <button type="button" data-v="mix">Mix<small>Real clips and AI, alternating</small></button>
      </div>
      <select id="smode" hidden><option value="stock">Stock</option><option value="ai_images">AI</option><option value="mix">Mix</option></select>
      <div class="hint" id="smodeHint"></div>
    </div>
    <div class="field" id="squalityField" hidden>
      <span class="lab">AI picture detail</span>
      <div class="seg" data-for="squality">
        <button type="button" data-v="fast">Fast<small>Quickest, a bit softer</small></button>
        <button type="button" data-v="standard">Standard<small>Balanced</small></button>
        <button type="button" data-v="high">High<small>Sharpest, slowest</small></button>
      </div>
      <select id="squality" hidden><option value="fast">Fast</option><option value="standard">Standard</option><option value="high">High</option></select>
    </div>
    <div id="saiSetup" class="notice" hidden>
      AI pictures need a one-time download (about 7 GB) of open-source software and models.
      Keep this window open while it downloads. If it stops, click the button again and it continues.
      <div style="margin-top:10px"><button class="ghost" id="ssetupBtn">Set up AI pictures</button></div>
    </div>
    <div class="field" id="sstyleField" hidden>
      <label for="simgstyle">Look of the AI pictures</label>
      <select id="simgstyle"></select>
      <div class="hint">Your story world above is added to every picture, so all parts look alike.</div>
    </div>
    <div class="field">
      <label for="slength">Length of each part <span id="slengthVal" style="font-weight:600">45 seconds</span></label>
      <input type="range" id="slength" min="30" max="90" step="5" value="45">
      <div class="hint">TikTok pays creators on videos over 60 seconds.</div>
    </div>
    <button class="primary needs-idle" id="planSeries">Plan my series</button>
    <div class="hint">Needs Ollama running, like the script writer. Parts are made one at a time with the picture and length choices above.</div>
  </div>
  <div id="seriesList"></div>
</section>

<!-- ======================= LIBRARY ======================= -->
<section class="panel" id="tab-library" hidden>
  <h1>Your videos</h1>
  <p class="sub">Every finished video lands here on its own: from both agent districts, Create, TikTok Shop and Series. Click one to watch it and get it ready to post.</p>
  <div class="card">
    <div class="libtop">
      <div class="seg libfilter" id="libFilter"></div>
      <button class="ghost" id="openFolder" type="button">Open videos folder</button>
    </div>
    <div class="hint" id="libFolder"></div>
    <div class="vgrid" id="videos"><div class="hint">Nothing yet.</div></div>
  </div>
</section>

<!-- ======================= SETTINGS ======================= -->
<section class="panel" id="tab-settings" hidden>
  <h1>Settings</h1>
  <p class="sub">Everything runs on your own computer.</p>
  <div class="card">
    <div class="field">
      <label for="pixabay">Pixabay API key (stock pictures and clips)</label>
      <input id="pixabay" type="password" autocomplete="off" placeholder="Paste your key here">
      <div class="hint">Free: make an account at <a href="https://pixabay.com/accounts/register/" target="_blank" rel="noopener">pixabay.com</a>, then your key is shown on <a href="https://pixabay.com/api/docs/" target="_blank" rel="noopener">pixabay.com/api/docs</a>.</div>
    </div>
    <div class="field">
      <label for="pexels">Pexels API key (optional)</label>
      <input id="pexels" type="password" autocomplete="off" placeholder="Paste your key here">
      <div class="hint">Pexels has paused new keys. If you already have one, it works here too.</div>
    </div>
    <div class="field"><label for="voice">Voice</label>
      <div class="row"><select id="voice" style="flex:1;min-width:220px"></select>
        <select id="vspeed" aria-label="Voice speed" style="width:auto"></select>
        <button class="ghost" id="vplay" type="button">▶ Play sample</button></div>
      <div class="hint" id="vhint">Andrew, Ava and Brian sound the most calm and natural. "Calm" speed reads a little slower.</div>
      <audio id="vaudio" hidden></audio>
    </div>
    <div class="field">
      <label for="aimem">Graphics memory (AI pictures)</label>
      <select id="aimem">
        <option value="auto">Automatic: normal, and switches to low memory by itself if a picture crashes</option>
        <option value="low">Low memory: smaller pictures, fits 4 to 8 GB graphics cards</option>
        <option value="cpu">Processor only: no graphics card, slowest</option>
      </select>
      <div class="hint" id="aimemHint">If the picture program stops with an error, pick Low memory. If a picture still fails, the video uses a free photo instead, so it always finishes.</div>
    </div>
    <div class="field">
      <label for="aimotion">AI scenes</label>
      <select id="aimotion">
        <option value="still">Still AI pictures with a slow camera move (fast)</option>
        <option value="video">Smooth AI video clips that move (a few minutes per scene)</option>
      </select>
      <div class="hint" id="aimotionHint">Video clips are made on your own graphics card for free with the open-source Wan 2.1 model. It needs a one-time download of about 7 GB. If a clip fails, that scene uses an AI picture instead, so the video always finishes.</div>
      <div class="row" id="vidSetupRow" hidden style="margin-top:8px"><button class="ghost" id="vidSetupBtn" type="button">Set up AI video (about 7 GB)</button><span class="hint" id="vidSetupMsg" style="margin:0"></span></div>
    </div>
    <div class="field">
      <label for="model">Script model (Ollama)</label>
      <input id="model" placeholder="llama3.2">
      <div class="hint">Any model you've downloaded with <code>ollama pull</code>. Bigger models write better scripts.</div>
    </div>
    <div class="field">
      <label for="hfid">Higgsfield API key (optional, for the paid AI creator)</label>
      <div class="row"><input id="hfid" type="password" autocomplete="off" placeholder="Key ID" style="flex:1;min-width:160px">
      <input id="hfsecret" type="password" autocomplete="off" placeholder="Key secret" style="flex:1;min-width:160px"></div>
      <div class="hint">Make one at <a href="https://console.higgsfield.ai" target="_blank" rel="noopener">console.higgsfield.ai</a>. Only used when a district's AI creator is set to Higgsfield, and each video then uses credits.</div>
    </div>
    <div class="field">
      <label for="ttkey">TikTok app (optional, to send videos to your TikTok drafts)</label>
      <div class="row"><input id="ttkey" type="password" autocomplete="off" placeholder="Client key" style="flex:1;min-width:160px">
      <input id="ttsecret" type="password" autocomplete="off" placeholder="Client secret" style="flex:1;min-width:160px"></div>
      <details class="hint" style="margin-top:8px"><summary>How to get these (free, about 10 minutes)</summary>
        <ol style="margin:8px 0 0;padding-left:20px">
          <li>Sign in at <a href="https://developers.tiktok.com" target="_blank" rel="noopener">developers.tiktok.com</a> and click <b>Manage apps</b> &gt; <b>Connect an app</b>.</li>
          <li>Add the products <b>Login Kit</b> (pick <b>Desktop</b>) and <b>Content Posting API</b>.</li>
          <li>Turn on the scopes <b>user.info.basic</b> and <b>video.upload</b>.</li>
          <li>Under Login Kit, add this redirect URI: <code id="ttredirect">http://localhost:8765/tiktok/callback/</code></li>
          <li>Copy the <b>Client key</b> and <b>Client secret</b> here and save. Then click <b>Connect TikTok</b> in each Agent Town district.</li>
        </ol>
        TikTok may ask you to submit the app for review before others can use it. For your own accounts you can add them as test users in the developer portal while it's in review.
      </details>
    </div>
    <div class="field">
      <label for="windsorKey">Windsor.ai API key (optional, reads your real TikTok numbers)</label>
      <div class="row"><input id="windsorKey" type="password" autocomplete="off" placeholder="Paste your key here" style="flex:1;min-width:220px">
        <button class="ghost" id="windsorSync" type="button">Sync TikTok stats now</button></div>
      <div class="hint" id="windsorMsg"></div>
      <details class="hint" style="margin-top:8px"><summary>Where to find it</summary>
        <ol style="margin:8px 0 0;padding-left:20px">
          <li>Sign in at <a href="https://onboard.windsor.ai" target="_blank" rel="noopener">onboard.windsor.ai</a>. Your TikTok account should already be connected under <b>TikTok Organic</b>.</li>
          <li>Open your account menu (top right) and copy the <b>API key</b>. It's also shown in the example URL on the <b>Data preview</b> page, after <code>api_key=</code>.</li>
          <li>Paste it here, click <b>Save settings</b>, then <b>Sync TikTok stats now</b>.</li>
        </ol>
        After that, the growth agents read views and new followers for your posted videos every 3 hours, so you don't have to type them in, and each district shows how close you are to 1,000 followers.
      </details>
    </div>
    <button class="ghost" id="save">Save settings</button>
    <span class="hint" id="saved" style="margin-left:10px"></span>
  </div>
  <div class="card">
    <h2>Updates</h2>
    <div class="about">
      <div id="updInfo">Checking...</div>
      <div><button class="ghost" id="updCheck" type="button">Check for updates now</button> <span class="hint" id="updMsg"></span></div>
    </div>
  </div>
  <div class="card">
    <h2>About</h2>
    <div class="about">
      <div>Shorts Maker is free and open source (MIT license). It updates itself when you open it.</div>
      <div><a href="https://github.com/ccrites108-creator/Shorts-Maker" target="_blank" rel="noopener">Source code, issues and ideas on GitHub</a></div>
      <div>AI can get facts wrong. Read every script before you post.</div>
    </div>
  </div>
</section>

</div>

<aside class="side empty" id="side">
  <div class="phone" id="phone">Your video will appear here</div>
  <div class="meta" id="meta" hidden>
    <b id="mtitle"></b>
    <p id="mdesc"></p>
    <div class="row">
      <button class="ghost" id="copyTitle">Copy title</button>
      <button class="ghost" id="copyDesc">Copy description</button>
      <a id="dl" class="ghost">Download</a>
    </div>
    <div class="post">
      <b>Post it</b>
      <p>Show the file, open the upload page, then drag the video onto it.</p>
      <div class="row">
        <button class="ghost" id="reveal">Show video file</button>
        <a class="ghost" href="https://www.youtube.com/upload" target="_blank" rel="noopener">YouTube</a>
        <a class="ghost" href="https://www.tiktok.com/upload" target="_blank" rel="noopener">TikTok</a>
      </div>
    </div>
    <p class="hint" style="margin-top:12px">Read the script text before posting. AI can get facts wrong.</p>
  </div>
</aside>
</div>
</main>
<footer>Shorts Maker · open source · MIT</footer>
<div class="upd" id="upd" hidden><span class="spin"></span><span id="updTxt"></span><button class="mini" id="updBtn" hidden>Refresh now</button></div>

<script>
const $ = id => document.getElementById(id);
let timer = null, current = null, cfg = {has_key: false, ai_ready: false}, opts = null;
let project = null, hooks = [], projectStory = null, seriesItems = [];

async function api(path, body) {
  const o = body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {};
  try { const r = await fetch(path, o); return await r.json(); }
  catch (e) { return {error: "Can't reach Shorts Maker. Is the black window still open?"}; }
}
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') e.className = v; else if (k.startsWith('on')) e[k] = v; else e.setAttribute(k, v);
  }
  kids.flat().forEach(c => e.append(c));
  return e;
}
const field = (label, input, cls = '') => el('div', {class: 'field ' + cls}, el('label', {}, label), input);
const miniBtn = (text, fn, disabled, label) => { const b = el('button', {class: 'mini', type: 'button', 'aria-label': label || text}, text); b.onclick = fn; b.disabled = !!disabled; return b; };
const setError = t => { $('error').textContent = t || ''; };

// ------------------------------------------------------------ tabs
function openTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('on', t.dataset.tab === name));
  document.querySelectorAll('.panel').forEach(p => p.hidden = p.id !== 'tab-' + name);
  $('side').hidden = name === 'settings' || name === 'town';
  document.querySelector('.grid').classList.toggle('solo', name === 'settings');
  document.querySelector('.grid').classList.toggle('wide', name === 'town');
  document.body.classList.toggle('townwide', name === 'town');
  clearInterval(townTimer); townTimer = null;
  if (name === 'town') { loadTown(); townTimer = setInterval(loadTown, 2000); setTimeout(cityHint, 100); }
  if (name === 'library') { loadVideos(); townTimer = setInterval(() => loadVideos(true), 5000); }
  if (name === 'series') loadSeries();
  if (name === 'shop') loadShop();
  if (name === 'clips') loadClips();
  if (name === 'shapes') loadShapes();
  try { location.hash = name; } catch (e) {}
}
document.querySelectorAll('.tab').forEach(t => t.onclick = () => openTab(t.dataset.tab));

// ------------------------------------------------------------ segmented controls
function syncSegs() {
  document.querySelectorAll('.seg').forEach(seg => [...seg.children].forEach(
    b => b.classList.toggle('on', b.dataset.v === $(seg.dataset.for).value)));
  document.querySelectorAll('#formats .fcard').forEach(c => c.classList.toggle('on', c.dataset.v === $('sformat').value));
  document.querySelectorAll('#shopFormats .fcard').forEach(c => c.classList.toggle('on', c.dataset.v === $('shopFormat').value));
}
document.addEventListener('click', e => {
  const b = e.target.closest('.seg button');
  if (b) {
    const sel = $(b.parentElement.dataset.for);
    sel.value = b.dataset.v;
    if (sel.onchange) sel.onchange();
    syncSegs();
  }
});

// ------------------------------------------------------------ settings & options
async function loadOptions() {
  opts = await api('/api/story-options');
  if (!opts.formats) return;
  const fill = (id, items) => $(id).innerHTML = items.map(x => `<option value="${x.key}">${x.name}</option>`).join('');
  fill('sformat', opts.formats); fill('tone', opts.tones); fill('ending', opts.endings);
  fill('sformat2', opts.formats); fill('stone', opts.tones);
  $('formats').innerHTML = '';
  opts.formats.forEach(f => {
    const c = el('button', {class: 'fcard', type: 'button', 'data-v': f.key},
      el('b', {}, f.name), el('span', {class: 't'}, f.tagline),
      el('div', {class: 'beats'}, f.beats.map(x => el('span', {class: 'beat'}, x))));
    c.onclick = () => { $('sformat').value = f.key; syncSegs(); };
    $('formats').append(c);
  });
  [['toneSeg', 'tone', opts.tones], ['endSeg', 'ending', opts.endings]].forEach(([box, , items]) => {
    $(box).innerHTML = '';
    items.forEach(x => $(box).append(el('button', {type: 'button', 'data-v': x.key}, x.name)));
  });
}

async function loadSettings() {
  const s = await api('/api/settings');
  if (s.error) { setError(s.error); return; }
  cfg = s;
  $('ver').textContent = s.version ? 'v' + s.version : '';
  $('pexels').placeholder = s.has_key ? 'Key saved. Paste a new one to replace it.' : 'Paste your key here';
  $('pixabay').placeholder = s.has_pixabay_key ? 'Key saved. Paste a new one to replace it.' : 'Paste your key here';
  $('model').value = s.ollama_model;
  $('hfid').placeholder = s.has_hf_key ? 'Key saved. Paste a new one to replace it.' : 'Key ID';
  $('hfsecret').placeholder = s.has_hf_key ? 'Saved' : 'Key secret';
  $('windsorKey').placeholder = s.has_windsor_key ? 'Key saved. Paste a new one to replace it.' : 'Paste your key here';
  $('windsorMsg').textContent = s.windsor_message || '';
  $('ttkey').placeholder = s.has_tiktok_app ? 'Saved. Paste a new one to replace it.' : 'Client key';
  $('ttsecret').placeholder = s.has_tiktok_app ? 'Saved' : 'Client secret';
  if (s.tiktok_redirect) $('ttredirect').textContent = s.tiktok_redirect;
  $('voice').innerHTML = s.voices.map(v => `<option value="${v[0]}">${v[1]}</option>`).join('');
  $('voice').value = s.voice;
  $('vspeed').innerHTML = (s.voice_speeds || []).map(v => `<option value="${v[0]}">${v[1]}</option>`).join('');
  $('vspeed').value = s.voice_speed || 'calm';
  $('mode').value = (!s.has_key && !s.has_pixabay_key && s.ai_ready) ? 'ai_images' : s.visual_mode;
  $('quality').value = s.ai_image_quality;
  $('aimem').value = s.ai_memory || 'auto';
  $('aimotion').value = s.ai_motion || 'still';
  $('vidSetupRow').hidden = !!s.video_ready || $('aimotion').value !== 'video';
  vidReady = !!s.video_ready;
  if (s.ai_low_remembered && (s.ai_memory || 'auto') === 'auto') $('aimemHint').textContent = 'A picture crashed earlier, so low-memory mode is already being used on this computer.';
  $('intro').value = s.intro_button || 'none';
  $('length').value = s.video_seconds || 45;
  $('imgstyle').innerHTML = '<option value="auto">Auto</option>' + (s.image_styles || []).map(x => `<option value="${x[0]}">${x[1]}</option>`).join('');
  $('imgstyle').value = s.image_style || 'auto';
  if (opts && opts.formats) {
    $('sformat').value = s.story_format; $('tone').value = s.story_tone; $('ending').value = s.story_ending;
    $('sformat2').value = s.story_format === 'explainer' ? 'mystery' : s.story_format; $('stone').value = s.story_tone;
  }
  updateFlow(); updateMode();
}

function updateMode() {
  const ai = $('mode').value !== 'stock', mix = $('mode').value === 'mix';
  $('qualityField').hidden = !ai;
  $('styleField').hidden = !ai;
  $('editor').classList.toggle('ai', ai); $('editor').classList.toggle('mix', mix);
  $('keyNotice').hidden = (ai && !mix) || cfg.has_key || cfg.has_pixabay_key;
  $('aiSetup').hidden = !(ai && !cfg.ai_ready);
  $('smode').value = $('mode').value; $('squality').value = $('quality').value;
  $('simgstyle').innerHTML = $('imgstyle').innerHTML; $('simgstyle').value = $('imgstyle').value;
  $('squalityField').hidden = !ai; $('sstyleField').hidden = !ai;
  $('saiSetup').hidden = !(ai && !cfg.ai_ready);
  $('smodeHint').textContent = mix
    ? 'Real clips on parts of the story, AI pictures on the rest, alternating scene by scene.'
    : ai
    ? 'Painted by an open-source AI on your own computer. Each picture can take minutes, so a part may take 15 to 30+ minutes.'
    : 'Real video clips and photos matched to each scene.';
  syncSegs(); updateLength();
  $('modeHint').textContent = mix
    ? 'Real video clips on scenes 1, 3, 5... and AI pictures on scenes 2, 4, 6... Real footage gives true motion; AI covers what cannot be filmed. Needs a Pixabay key and AI set up.'
    : ai
    ? 'Pictures are painted by an open-source AI on your own computer. On built-in graphics each picture can take several minutes, so a video may take 15 to 30+ minutes.'
    : 'Real video clips and photos matched to each scene.';
}
$('mode').onchange = updateMode;
$('smode').onchange = () => { $('mode').value = $('smode').value; updateMode(); };
$('windsorSync').onclick = async () => {
  const b = $('windsorSync'); b.disabled = true; $('windsorMsg').textContent = 'Reading your TikTok numbers from Windsor.ai...';
  const r = await api('/api/windsor/sync', {});
  b.disabled = false; $('windsorMsg').textContent = r.error || r.message || '';
};
let vidReady = false;
$('aimotion').onchange = async () => {
  await api('/api/settings', {ai_motion: $('aimotion').value});
  $('vidSetupRow').hidden = vidReady || $('aimotion').value !== 'video';
  $('saved').textContent = 'Saved.'; setTimeout(() => $('saved').textContent = '', 2500);
};
$('vidSetupBtn').onclick = async () => {
  const r = await api('/api/setup-ai-video', {});
  if (r.error) { setError(r.error); return; }
  $('vidSetupBtn').disabled = true;
  const t = setInterval(async () => {
    const s = await api('/api/status?id=' + r.id);
    $('vidSetupMsg').textContent = (s.pct ? s.pct + '% · ' : '') + (s.message || s.error || '');
    if (s.state && s.state !== 'running') { clearInterval(t); $('vidSetupBtn').disabled = false; if (s.state === 'done') loadSettings(); }
  }, 1500);
};
let voicePicked = false;
const saveVoice = () => api('/api/settings', {voice: $('voice').value, voice_picked: true, voice_speed: $('vspeed').value})
  .then(() => { $('saved').textContent = 'Saved.'; setTimeout(() => $('saved').textContent = '', 2500); });
$('voice').onchange = () => { voicePicked = true; saveVoice(); };
$('vspeed').onchange = () => { voicePicked = true; saveVoice(); };
$('vplay').onclick = async () => {
  const a = $('vaudio'), b = $('vplay');
  b.disabled = true; b.textContent = 'Loading...';
  try {
    const r = await fetch(`/api/voice/preview?voice=${encodeURIComponent($('voice').value)}&speed=${encodeURIComponent($('vspeed').value)}`);
    if (!r.ok) { const j = await r.json().catch(() => ({})); setError(j.error || 'The sample did not load.'); return; }
    a.src = URL.createObjectURL(await r.blob()); await a.play(); setError('');
  } catch (e) { setError('The sample did not play.'); }
  finally { b.disabled = false; b.textContent = '▶ Play sample'; }
};
$('aimem').onchange = () => api('/api/settings', {ai_memory: $('aimem').value}).then(() => { $('saved').textContent = 'Saved.'; setTimeout(() => $('saved').textContent = '', 2500); });
$('squality').onchange = () => { $('quality').value = $('squality').value; syncSegs(); };
$('simgstyle').onchange = () => { $('imgstyle').value = $('simgstyle').value; };
$('imgstyle').onchange = () => { $('simgstyle').value = $('imgstyle').value; };
$('quality').onchange = () => { $('squality').value = $('quality').value; syncSegs(); };
$('slength').oninput = () => { $('length').value = $('slength').value; updateLength(); };

function updateLength() {
  const sec = +$('length').value, scenes = Math.max(4, Math.min(12, Math.round(sec / 7.5)));
  $('lengthVal').textContent = sec + ' seconds'; $('slength').value = sec; $('slengthVal').textContent = sec + ' seconds';
  const pct = (sec - 30) / 60 * 100;
  $('length').style.background = $('slength').style.background = `linear-gradient(to right, var(--accent) ${pct}%, var(--card2) ${pct}%)`;
  $('lengthHint').textContent = 'About ' + scenes + ' scenes.' +
    ($('mode').value !== 'stock' ? ' With AI pictures, every scene is painted one by one, so longer videos take much longer.' : '');
}
$('length').oninput = updateLength;

$('save').onclick = async () => {
  await api('/api/settings', {pexels_key: $('pexels').value, pixabay_key: $('pixabay').value,
                              higgsfield_key_id: $('hfid').value, higgsfield_key_secret: $('hfsecret').value,
                              tiktok_client_key: $('ttkey').value, tiktok_client_secret: $('ttsecret').value,
                              windsor_api_key: $('windsorKey').value,
                              ollama_model: $('model').value, voice: $('voice').value, voice_picked: voicePicked,
                              voice_speed: $('vspeed').value});
  $('pexels').value = ''; $('pixabay').value = ''; $('hfid').value = ''; $('hfsecret').value = ''; $('ttkey').value = ''; $('ttsecret').value = ''; $('windsorKey').value = '';
  $('saved').textContent = 'Saved.'; setTimeout(() => $('saved').textContent = '', 2500);
  loadSettings();
};

function goLabel() { return $('flow').value === 'project' ? 'Write the script' : 'Make my video'; }
function updateFlow() {
  $('go').textContent = goLabel();
  $('flowHint').textContent = $('flow').value === 'project'
    ? 'Writes the script first, so you can edit and rewrite scenes, pictures and the hook before the video is made.'
    : 'One click: type an idea and get a finished video.';
  syncSegs();
}
$('flow').onchange = updateFlow;

// ------------------------------------------------------------ jobs
function storyBody() {
  return {story_format: $('sformat').value, tone: $('tone').value, ending: $('ending').value, bible: $('bible').value.trim()};
}
function lookBody() {
  return {mode: $('mode').value, quality: $('quality').value, seconds: +$('length').value,
          image_style: $('imgstyle').value, intro: $('intro').value};
}
function renderSteps(items) {
  $('steps').innerHTML = '';
  items.forEach(i => $('steps').append(el('li', {class: i.state}, el('span', {class: 'dot'}), el('span', {}, i.label))));
}
function setBusy(b, label) {
  document.querySelectorAll('.needs-idle, #go, #planSeries').forEach(x => x.disabled = b);
  document.querySelectorAll('.partbtn').forEach(x => x.disabled = b);
  if (label !== undefined) $('go').textContent = label;
}
function watch(id, first, steps) {
  setError(''); setBusy(true);
  $('progress').hidden = false; $('fill').style.width = '4%'; $('msg').textContent = first || '';
  renderSteps(steps || []);
  clearInterval(timer);
  timer = setInterval(() => poll(id), 1500);
}
function finish() {
  clearInterval(timer); loadUnfinished();
  setBusy(false, goLabel()); $('setupBtn').disabled = $('ssetupBtn').disabled = false; $('progress').hidden = true;
}
function waitingPhone() { $('side').classList.remove('empty'); $('phone').classList.remove('has'); $('phone').textContent = 'Working on it. This takes a while.'; $('meta').hidden = true; }

async function poll(id) {
  const s = await api('/api/status?id=' + id);
  if (s.error && !s.state) { finish(); setError(s.error); return; }
  $('fill').style.width = (s.pct || 0) + '%';
  $('msg').textContent = s.message || '';
  renderSteps(s.steps || []);
  if (s.state === 'done') {
    finish();
    const r = s.result || {};
    if (s.kind === 'setup') { await loadSettings(); $('modeHint').textContent = 'AI pictures are ready to use.'; return; }
    if (s.kind === 'draft') {
      project = r.script; hooks = []; renderEditor(); $('editor').hidden = false;
      $('editor').scrollIntoView({behavior: 'smooth'}); return;
    }
    if (s.kind === 'hooks') { hooks = r.hooks; renderEditor(); return; }
    if (s.kind === 'rewrite') {
      if (project && project.scenes[r.index]) project.scenes[r.index] = Object.assign({}, project.scenes[r.index], r.scene);
      renderEditor(); return;
    }
    if (s.kind === 'clipsetup') { loadClips(); return; }
    if (s.kind === 'shapesetup') { loadShapes(); return; }
    if (s.kind === 'cliplink') {
      $('clipLink').value = ''; $('clipUpMsg').textContent = 'Added ' + r.source.name + '. Now find the best moments.';
      clipId = r.source.id; clipPicks = new Set(); clipTitles = {}; loadClips(); return;
    }
    if (s.kind === 'clipfind') {
      setError((r.warnings || []).join('\n\n'));
      clipPicks = new Set(); clipTitles = {};
      await loadClips(); $('clipMomentsCard').scrollIntoView({behavior: 'smooth'}); return;
    }
    if (s.kind === 'series') {
      await loadSeries();
      setError(r.note ? 'Heads up: ' + r.note : '');
      return;
    }
    show(r.name, r.title, r.description);
    setError((r.warnings || []).join('\n\n'));
    if (s.kind === 'clips') {
      const n = (r.videos || []).length, d = r.district ? ($('clipSend').selectedOptions[0] || {}).textContent : '';
      $('clipDone').hidden = false;
      $('clipDone').textContent = `Made ${n} clip${n > 1 ? 's' : ''}. The last one is playing; all of them are in Library with their captions.`
        + (d ? ` ${d.replace('Send to ', '').replace("'s Publisher", '')} has them scheduled for its posting times.` : '');
    }
    if (s.kind === 'shapes') {
      const n = (r.videos || []).length, d = r.district ? ($('shapeSend').selectedOptions[0] || {}).textContent : '';
      $('shapeDone').hidden = false;
      $('shapeDone').textContent = `Made ${n} Shape Drop video${n > 1 ? 's' : ''}. The last one is playing; all of them are in Library with their captions.`
        + (d ? ` ${d.replace('Send to ', '').replace("'s Publisher", '')} has them scheduled for its posting times.` : '');
    }
    if (s.kind === 'shop') {
      const n = (r.videos || []).length;
      $('shopDone').hidden = false;
      $('shopDone').textContent = n > 1 ? `Made ${n} videos. The last one is playing; find them all in Library, each with its own caption.`
                                        : 'Your video is ready. Copy the description for the caption and hashtags.';
    }
    loadVideos(); loadSeries();
  } else if (s.state === 'error') {
    finish();
    if (s.kind === 'video') { $('phone').classList.remove('has'); $('phone').textContent = 'Your video will appear here'; }
    setError(s.message); loadSettings();
  }
}

// ------------------------------------------------------------ creating
$('go').onclick = async () => {
  const idea = $('idea').value.trim();
  setError('');
  if (!idea) { setError('Type an idea first.'); return; }
  if ($('flow').value === 'project') {
    projectStory = storyBody();
    const res = await api('/api/draft', Object.assign({idea, style: $('style').value, seconds: +$('length').value}, projectStory));
    if (res.error) { setError(res.error); return; }
    watch(res.id, 'Writing the script...'); $('go').textContent = 'Writing the script...';
    return;
  }
  const res = await api('/api/generate', Object.assign({idea, style: $('style').value}, lookBody(), storyBody()));
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Making your video...', [{label: 'Write the script', state: 'active'}]);
  $('go').textContent = 'Making your video...'; waitingPhone();
};

$('makeProject').onclick = async () => {
  const res = await api('/api/generate', Object.assign({idea: $('idea').value.trim(), script: project},
    lookBody(), projectStory || storyBody()));
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Making your video...'); $('go').textContent = 'Making your video...'; waitingPhone();
  window.scrollTo({top: 0, behavior: 'smooth'});
};

$('ssetupBtn').onclick = () => $('setupBtn').click();
$('setupBtn').onclick = async () => {
  setError('');
  const res = await api('/api/setup-ai', {});
  if (res.error) { setError(res.error); return; }
  $('setupBtn').disabled = $('ssetupBtn').disabled = true; watch(res.id, 'Starting the download...');
};

async function loadUnfinished() {
  const items = ((await api('/api/unfinished')).items) || [];
  const box = $('resumeBox');
  box.hidden = !items.length; box.innerHTML = '';
  items.forEach(it => box.append(el('div', {style: 'margin:4px 0'},
    el('b', {}, (it.idea || 'Unfinished video').slice(0, 60)), ' · ' + it.done + ' of ' + it.total + ' scenes finished  ',
    el('button', {class: 'ghost', onclick: () => resumeVideo(it.key)}, 'Continue'), ' ',
    el('button', {class: 'ghost', onclick: async () => { await api('/api/discard', {key: it.key}); loadUnfinished(); }}, 'Discard'))));
}
async function resumeVideo(key) {
  const res = await api('/api/resume', {key});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Picking up where it left off...', [{label: 'Picking up where it left off', state: 'active'}]);
  waitingPhone();
}

// ------------------------------------------------------------ project editor
function updateProjLen() {
  const words = project.scenes.reduce((n, s) => n + s.narration.split(/\s+/).filter(Boolean).length, 0);
  $('projLen').textContent = 'About ' + Math.round(words / 2.5) + ' seconds spoken, ' + project.scenes.length + ' scenes.';
}
function styleOptions(selected) {
  const sel = el('select', {});
  sel.append(el('option', {value: ''}, 'Same as the whole project'));
  (cfg.image_styles || []).forEach(([k, name]) => sel.append(el('option', {value: k}, name)));
  sel.value = selected || '';
  return sel;
}
const PRESETS = [['Punchier', 'Make it shorter and punchier.'], ['More dramatic', 'Make it more dramatic and vivid.'],
  ['Add a surprising fact', 'Add one surprising, true detail.'], ['Simpler words', 'Use simpler words a 10 year old understands.'],
  ['New picture idea', 'Keep the narration but give it a completely different, more striking picture.']];

function renderBeatBar() {
  const fmt = opts && opts.formats ? opts.formats.find(f => f.key === (projectStory || storyBody()).story_format) : null;
  const bar = $('beatbar'); bar.innerHTML = '';
  if (!fmt) return;
  const hit = new Set(project.scenes.map(s => (s.beat || '').toLowerCase()));
  fmt.beats.forEach(b => bar.append(el('span', {class: 'beat' + (hit.has(b.toLowerCase()) ? ' hit' : '')}, b)));
}

function renderEditor() {
  $('ptitle').value = project.title; $('pdesc').value = project.description;
  const box = $('scenes'); box.innerHTML = '';
  const last = project.scenes.length - 1;
  project.scenes.forEach((sc, i) => {
    const nar = el('textarea', {rows: '3'}); nar.value = sc.narration;
    nar.oninput = () => { sc.narration = nar.value; updateProjLen(); };
    const img = el('textarea', {rows: '2', placeholder: 'Describe the picture: the subject, the setting, the light'}); img.value = sc.image_prompt;
    img.oninput = () => { sc.image_prompt = img.value; };
    const look = styleOptions(sc.style); look.onchange = () => { sc.style = look.value; };
    const q = el('input', {placeholder: 'e.g. desert ruins'}); q.value = sc.visual_query;
    q.oninput = () => { sc.visual_query = q.value; };
    const head = el('div', {class: 'sh'},
      el('span', {}, el('b', {}, i === 0 ? 'Scene 1 · Hook' : 'Scene ' + (i + 1)), sc.beat ? el('span', {class: 'tag'}, sc.beat) : ''),
      el('span', {class: 'acts'},
        miniBtn('↑', () => moveScene(i, -1), i === 0, 'Move up'), miniBtn('↓', () => moveScene(i, 1), i === last, 'Move down'),
        miniBtn('✕', () => removeScene(i), project.scenes.length <= 2, 'Remove scene')));
    const card = el('div', {class: 'scene'}, head,
      field(i === 0 ? 'Hook: the first thing people hear' : 'What the voice says', nar));

    // rewrite tools
    const inst = el('input', {placeholder: 'Or tell it what to change, e.g. "mention the year"', maxlength: '300'});
    const run = text => rewriteScene(i, text || inst.value);
    const go = el('button', {class: 'ghost needs-idle', type: 'button'}, 'Rewrite');
    go.onclick = () => run();
    card.append(el('details', {}, el('summary', {}, 'Rewrite this scene'),
      el('div', {class: 'rw'},
        el('div', {class: 'row'}, PRESETS.map(([n, t]) => { const b = el('button', {class: 'mini needs-idle', type: 'button'}, n); b.onclick = () => run(t); return b; })),
        el('div', {class: 'row'}, el('div', {style: 'flex:1;min-width:180px'}, inst), go))));

    if (i === 0) {
      const hb = el('button', {class: 'ghost needs-idle', type: 'button', style: 'margin-top:12px'}, 'Suggest new hooks');
      hb.onclick = suggestHooks;
      card.append(el('div', {}, hb, el('div', {class: 'chips'}, hooks.map(h => {
        const c = el('button', {class: 'chip needs-idle', type: 'button'}, el('small', {}, h.type), h.text);
        c.onclick = () => { project.scenes[0].narration = h.text; renderEditor(); };
        return c;
      }))));
    }
    const fresh = el('input', {type: 'checkbox'}); fresh.checked = !!sc.fresh;
    fresh.onchange = () => { sc.fresh = fresh.checked; };
    card.append(el('div', {class: 'ai-only', style: 'margin-top:12px'}, field('Picture', img), field('Look of this picture', look),
                  el('label', {class: 'check'}, fresh, ' Paint this picture again (otherwise the last one is reused)')),
                el('div', {class: 'stock-only', style: 'margin-top:12px'}, field('Stock footage search words', q)));
    box.append(card);
  });
  updateProjLen(); renderBeatBar();
  $('editor').classList.toggle('ai', $('mode').value !== 'stock'); $('editor').classList.toggle('mix', $('mode').value === 'mix');
}
function moveScene(i, d) { const j = i + d, s = project.scenes; if (j < 0 || j >= s.length) return; [s[i], s[j]] = [s[j], s[i]]; renderEditor(); }
function removeScene(i) { project.scenes.splice(i, 1); renderEditor(); }
$('addScene').onclick = () => { project.scenes.push({narration: '', image_prompt: '', visual_query: '', style: ''}); renderEditor(); };
$('ptitle').oninput = () => { if (project) project.title = $('ptitle').value; };
$('pdesc').oninput = () => { if (project) project.description = $('pdesc').value; };

async function suggestHooks() {
  const res = await api('/api/hooks', {idea: $('idea').value, script: project});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Thinking up new hooks...');
}
async function rewriteScene(index, instruction) {
  if (!String(instruction || '').trim()) { setError('Pick a quick option or type what to change.'); return; }
  const res = await api('/api/rewrite', Object.assign({script: project, index, instruction}, projectStory || storyBody()));
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Rewriting scene ' + (index + 1) + '...');
}

// ------------------------------------------------------------ preview & library
function show(name, title, desc) {
  current = {name, title, desc};
  const ph = $('phone'); ph.innerHTML = ''; ph.classList.add('has');
  const v = el('video', {controls: '', autoplay: '', playsinline: ''});
  v.src = '/video/' + encodeURIComponent(name) + '?t=' + Date.now();
  ph.append(v);
  $('mtitle').textContent = title; $('mdesc').textContent = desc || '';
  $('dl').href = '/video/' + encodeURIComponent(name) + '?download=1';
  $('meta').hidden = false; $('side').classList.remove('empty');
  if (window.innerWidth < 940) window.scrollTo({top: 0, behavior: 'smooth'});
}
async function removeVideo(name) {
  if (current && current.name === name) { // Windows won't delete a file that is open
    $('phone').classList.remove('has'); $('phone').innerHTML = 'Your video will appear here'; $('meta').hidden = true; current = null;
  }
  await new Promise(r => setTimeout(r, 300));
  const res = await api('/api/delete', {name});
  if (res.error) setError(res.error);
  loadVideos();
}
let libFilter = 'all', libItems = [], libSig = '';
const LIB_FILTERS = [['all', 'All'], ['whatif', 'What If agents'], ['shop', 'Shop agents'], ['clips', 'Clip Studio'], ['shapes', 'Shape Drops'], ['mine', 'Made by you']];
const STATUS = {ready: 'Waiting to post', sent: 'In TikTok drafts', posted: 'Posted'};
function renderLibFilter() {
  const box = $('libFilter'); box.innerHTML = '';
  LIB_FILTERS.forEach(([k, label]) => {
    const n = k === 'all' ? libItems.length : libItems.filter(it => k === 'mine' ? !['whatif', 'shop', 'clips', 'shapes'].includes(it.source) : it.source === k).length;
    const b = el('button', {type: 'button', class: libFilter === k ? 'on' : ''}, `${label} (${n})`);
    b.onclick = () => { libFilter = k; renderLibFilter(); renderVideos(); };
    box.append(b);
  });
}
async function loadVideos(quiet) {
  const items = await api('/api/videos');
  if (!Array.isArray(items)) return;
  const sig = items.map(it => it.name + (it.status || '')).join('|');
  if (quiet && sig === libSig) return;   // nothing new: don't reset the thumbnails
  libSig = sig; libItems = items;
  renderLibFilter(); renderVideos();
  if (!$('libFolder').textContent) {
    const f = await api('/api/videos/folder');
    if (f.folder) $('libFolder').textContent = 'Saved on this computer in: ' + f.folder;
  }
}
function renderVideos() {
  const items = libItems.filter(it => libFilter === 'all' ? true : libFilter === 'mine' ? !['whatif', 'shop', 'clips', 'shapes'].includes(it.source) : it.source === libFilter);
  const box = $('videos'); box.innerHTML = '';
  if (!items.length) { box.append(el('div', {class: 'hint'}, libItems.length ? 'No videos from here yet.' : 'Nothing yet. Finished videos show up here by themselves.')); return; }
  items.forEach(it => {
    const v = el('video', {muted: '', preload: 'metadata', playsinline: '', tabindex: '-1'});
    v.muted = true; v.src = '/video/' + encodeURIComponent(it.name) + '#t=0.6';
    const th = el('div', {class: 'th', role: 'button', tabindex: '0', 'aria-label': 'Play ' + it.title}, v);
    th.onclick = () => show(it.name, it.title, it.desc || '');
    th.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); th.onclick(); } };
    const tags = el('div', {class: 'tags'}, el('span', {class: 'vtag ' + it.source}, it.source_name || 'Video'));
    if (it.status) tags.append(el('span', {class: 'vtag ' + it.status}, it.status === 'ready' && it.post_at ? 'Post ' + it.post_at : STATUS[it.status] || it.status));
    const del = el('div', {class: 'd'});
    const idle = () => { del.innerHTML = ''; del.append(miniBtn('Delete…', ask, false, 'Delete video')); };
    const ask = () => { del.innerHTML = ''; del.append(miniBtn('Delete', () => removeVideo(it.name)), miniBtn('Keep', idle)); del.firstChild.classList.add('danger'); };
    idle();
    box.append(el('div', {class: 'vcard'}, th, tags, el('div', {class: 't'}, it.title), el('div', {class: 'w'}, it.when || ''), del));
  });
}
$('openFolder').onclick = async () => {
  const res = await api('/api/reveal', {});
  if (res.error) setError(res.error);
};
$('reveal').onclick = async () => {
  if (!current) return;
  const res = await api('/api/reveal', {name: current.name});
  if (res.error) setError(res.error);
};
$('copyTitle').onclick = () => navigator.clipboard.writeText(current.title);
$('copyDesc').onclick = () => navigator.clipboard.writeText(current.desc);

// ------------------------------------------------------------ series
$('planSeries').onclick = async () => {
  const topic = $('stopic').value.trim();
  if (!topic) { setError('Type what the series is about first.'); return; }
  const res = await api('/api/series/plan', {topic, parts: +$('sparts').value, story_format: $('sformat2').value,
    tone: $('stone').value, bible: $('sbible').value.trim()});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Planning the series...');
};

async function loadSeries() {
  seriesItems = ((await api('/api/series')).items) || [];
  const box = $('seriesList'); box.innerHTML = '';
  if (!seriesItems.length) { box.append(el('div', {class: 'hint'}, 'No series yet. Plan one above.')); return; }
  seriesItems.forEach(s => {
    const made = s.parts.filter(p => p.video).length;
    const fmt = opts && opts.formats ? (opts.formats.find(f => f.key === s.format) || {}).name : s.format;
    const card = el('div', {class: 'series'},
      el('div', {class: 'sh'}, el('div', {}, el('h3', {style: 'margin:0'}, s.title),
        el('div', {class: 'hint', style: 'margin:0'}, `${fmt || ''} · ${made} of ${s.parts.length} made`)),
        el('span', {class: 'acts'}, miniBtn('Save changes', () => saveSeries(s)), askDelete(s))));
    s.parts.forEach((p, i) => {
      const t = el('input', {'aria-label': 'Part ' + (i + 1) + ' title'}); t.value = p.title; t.oninput = () => p.title = t.value;
      const d = el('textarea', {'aria-label': 'Part ' + (i + 1) + ' idea'}); d.value = p.idea; d.oninput = () => p.idea = d.value;
      const mk = el('button', {class: 'ghost partbtn', type: 'button'}, p.video ? 'Remake' : 'Make part');
      mk.onclick = () => makePart(s, i);
      const acts = el('div', {class: 'pa'}, mk);
      if (p.video) {
        const w = el('button', {class: 'ghost', type: 'button'}, 'Watch');
        w.onclick = () => show(p.video, p.title, p.idea);
        acts.append(w);
      }
      card.append(el('div', {class: 'part' + (p.video ? ' made' : '')}, el('div', {class: 'n'}, p.video ? '✓' : String(i + 1)),
        el('div', {}, t, d, p.teaser ? el('div', {class: 'hint'}, 'Teaser: ' + p.teaser) : ''), acts));
    });
    box.append(card);
  });
}
function askDelete(s) {
  const wrap = el('span', {class: 'acts'});
  const idle = () => { wrap.innerHTML = ''; wrap.append(miniBtn('Delete…', ask, false, 'Delete series')); };
  const ask = () => { wrap.innerHTML = ''; const y = miniBtn('Delete', async () => { await api('/api/series/delete', {id: s.id}); loadSeries(); });
    y.classList.add('danger'); wrap.append(y, miniBtn('Keep', idle)); };
  idle(); return wrap;
}
async function saveSeries(s) {
  const res = await api('/api/series/save', {series: s});
  setError(res.error || '');
  if (!res.error) loadSeries();
}
async function makePart(s, i) {
  await api('/api/series/save', {series: s}); // keep any edits to this part's idea
  const res = await api('/api/generate', Object.assign({idea: s.parts[i].idea, series_id: s.id, part_index: i}, lookBody()));
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Making part ' + (i + 1) + ' of ' + s.parts.length + '...', [{label: 'Write the script', state: 'active'}]);
  waitingPhone();
  window.scrollTo({top: 0, behavior: 'smooth'});
}

// ------------------------------------------------------------ tiktok shop
let shopOpts = null, shopProducts = [], shopId = null, shopImages = null;
$('plength').oninput = () => $('plengthVal').textContent = $('plength').value + ' seconds';
async function loadShop() {
  if (!shopOpts) {
    shopOpts = await api('/api/shop/options');
    if (!shopOpts.formats) { shopOpts = null; return; }
    $('shopFormat').innerHTML = shopOpts.formats.map(f => `<option value="${f.key}">${f.name}</option>`).join('');
    $('shopCta').innerHTML = shopOpts.ctas.map(c => `<option value="${c.key}">${c.name}</option>`).join('');
    $('shopFormats').innerHTML = '';
    shopOpts.formats.forEach(f => {
      const c = el('button', {class: 'fcard', type: 'button', 'data-v': f.key},
        el('b', {}, f.name), el('span', {class: 't'}, f.tagline),
        el('div', {class: 'beats'}, f.beats.map(x => el('span', {class: 'beat'}, x))));
      c.onclick = () => { $('shopFormat').value = f.key; syncSegs(); };
      $('shopFormats').append(c);
    });
    $('ctaSeg').innerHTML = '';
    shopOpts.ctas.forEach(c => $('ctaSeg').append(el('button', {type: 'button', 'data-v': c.key}, c.name)));
    syncSegs();
  }
  shopProducts = ((await api('/api/shop/products')).items) || [];
  renderProducts();
  if (!$('shopCreator').firstChild) $('shopCreator').append(creatorPicker('shop'));
}
function renderProducts() {
  $('prodCard').hidden = !shopProducts.length;
  $('prods').innerHTML = '';
  shopProducts.forEach(p => {
    const use = el('button', {type: 'button', title: 'Use this product'}, p.name.slice(0, 40));
    use.onclick = () => fillProduct(p);
    const del = el('button', {type: 'button', 'aria-label': 'Delete ' + p.name, title: 'Delete'}, '✕');
    del.onclick = async () => { await api('/api/shop/delete', {id: p.id}); if (shopId === p.id) fillProduct(null); loadShop(); };
    $('prods').append(el('span', {class: 'prod' + (p.id === shopId ? ' on' : '')}, use, del));
  });
}
function fillProduct(p) {
  shopId = p ? p.id : null; shopImages = null;
  $('pname').value = p ? p.name : ''; $('pfeat').value = p ? p.features.join('\n') : '';
  $('pprice').value = p ? p.price : ''; $('paud').value = p ? p.audience : ''; $('plink').value = p ? p.link : '';
  $('pphotos').value = '';
  $('pthumbs').innerHTML = '';
  (p ? p.photo_urls : []).forEach(u => $('pthumbs').append(el('img', {src: u, alt: ''})));
  renderProducts();
}
$('pname').oninput = () => { // a different product name means a new product, unless it's just a small edit
  const p = shopProducts.find(x => x.id === shopId);
  if (p && $('pname').value.trim().toLowerCase().slice(0, 6) !== p.name.toLowerCase().slice(0, 6)) { shopId = null; renderProducts(); }
};
function shrink(file) {
  return new Promise(res => {
    const r = new FileReader();
    r.onload = () => { const img = new Image(); img.onload = () => {
      const k = Math.min(1, 1600 / Math.max(img.width, img.height));
      const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
      res(c.toDataURL('image/jpeg', 0.88)); }; img.onerror = () => res(null); img.src = r.result; };
    r.onerror = () => res(null); r.readAsDataURL(file);
  });
}
$('pphotos').onchange = async () => {
  const files = [...$('pphotos').files].slice(0, 6);
  shopImages = (await Promise.all(files.map(shrink))).filter(Boolean);
  $('pthumbs').innerHTML = '';
  shopImages.forEach(u => $('pthumbs').append(el('img', {src: u, alt: ''})));
};
$('shopGo').onclick = async () => {
  setError(''); $('shopDone').hidden = true;
  const product = {id: shopId, name: $('pname').value.trim(), features: $('pfeat').value, price: $('pprice').value.trim(),
                   audience: $('paud').value.trim(), link: $('plink').value.trim()};
  if (!product.name) { setError("Type the product's name first."); return; }
  const body = {product}; if (shopImages) body.images = shopImages;
  const saved = await api('/api/shop/save', body);
  if (saved.error) { setError(saved.error); return; }
  shopId = saved.product.id; shopImages = null;
  const look = lookBody();
  const res = await api('/api/shop/generate', {product_id: shopId, format: $('shopFormat').value, cta: $('shopCta').value,
    count: +$('shopCount').value, seconds: +$('plength').value, mode: look.mode, ugc: $('shopUgc').value,
    image_style: look.image_style === 'auto' ? '' : look.image_style});
  if (res.error) { setError(res.error); return; }
  const n = +$('shopCount').value;
  watch(res.id, `Making ${n} product video${n > 1 ? 's' : ''}...`, [{label: 'Write the script', state: 'active'}]);
  waitingPhone(); loadShop();
  window.scrollTo({top: 0, behavior: 'smooth'});
};

// ------------------------------------------------------------ clip studio
let clipSources = [], clipId = null, clipSource = null, clipPicks = new Set(), clipTitles = {}, clipDistricts = null;
const fmtLen = s => { s = Math.round(s || 0); return s >= 3600 ? `${Math.floor(s / 3600)}:${String(Math.floor(s % 3600 / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
async function loadClips() {
  const d = await api('/api/clips');
  if (d.error) { setError(d.error); return; }
  $('clipSetup').hidden = !(d.missing || []).length;
  if (!clipDistricts) {
    clipDistricts = d.districts || [];
    clipDistricts.forEach(([k, n]) => $('clipSend').append(el('option', {value: k}, 'Send to ' + n + "'s Publisher")));
  }
  clipSources = d.sources || [];
  if (!clipSources.some(x => x.id === clipId)) clipId = clipSources.length ? clipSources[0].id : null;
  renderClipSources();
  clipSource = clipId ? await api('/api/clips/source?id=' + clipId) : null;
  if (clipSource && clipSource.error) clipSource = null;
  $('clipFindCard').hidden = !clipSource;
  renderMoments();
}
function renderClipSources() {
  const box = $('clipSources'); box.innerHTML = '';
  clipSources.forEach(x => {
    const del = miniBtn('Remove', async e => { e.stopPropagation(); await api('/api/clips/delete', {id: x.id}); if (clipId === x.id) clipId = null; loadClips(); }, false, 'Remove ' + x.name);
    const row = el('div', {class: 'src' + (x.id === clipId ? ' on' : ''), role: 'button', tabindex: '0'},
      el('span', {class: 'n'}, x.name), el('small', {}, fmtLen(x.duration) + ((x.moments || []).length ? ` · ${(x.moments || []).length} moments` : '')), del);
    row.onclick = () => { if (clipId !== x.id) { clipId = x.id; clipPicks = new Set(); clipTitles = {}; $('clipDone').hidden = true; loadClips(); } };
    row.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); row.onclick(); } };
    box.append(row);
  });
}
function renderMoments() {
  const ms = (clipSource && clipSource.moments) || [];
  $('clipMomentsCard').hidden = !ms.length;
  const box = $('clipMoments'); box.innerHTML = '';
  if (ms.length && !clipPicks.size) ms.slice(0, 3).forEach((_, i) => clipPicks.add(i));
  ms.forEach((m, i) => {
    const cb = el('input', {type: 'checkbox', 'aria-label': 'Make this clip'}); cb.checked = clipPicks.has(i);
    const card = el('div', {class: 'moment' + (cb.checked ? ' on' : '')});
    cb.onchange = () => { cb.checked ? clipPicks.add(i) : clipPicks.delete(i); card.classList.toggle('on', cb.checked); updateClipBtn(); };
    const t = el('input', {maxlength: '70', 'aria-label': 'Hook title'}); t.value = clipTitles[i] || m.title;
    t.oninput = () => { clipTitles[i] = t.value; };
    const sc = el('span', {class: 'score' + (m.score >= 75 ? '' : m.score >= 50 ? ' mid' : ' low')}, String(m.score));
    card.append(cb, el('div', {},
      el('div', {class: 'top'}, sc, `${fmtLen(m.start)} - ${fmtLen(m.end)} · ${Math.round(m.end - m.start)} seconds`),
      el('div', {style: 'margin-top:6px'}, t),
      m.why ? el('div', {class: 'why'}, m.why) : '',
      el('details', {}, el('summary', {}, "What's said"), el('div', {}, m.text || ''))));
    box.append(card);
  });
  updateClipBtn();
}
function updateClipBtn() { const n = clipPicks.size; $('clipMake').textContent = n ? `Make ${n} clip${n > 1 ? 's' : ''}` : 'Tick a moment to make'; }
$('clipSetupBtn').onclick = async () => {
  const res = await api('/api/clips/setup', {});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Getting Clip Studio ready...');
};
$('clipFile').onchange = () => {
  const f = $('clipFile').files[0];
  if (!f) return;
  const xhr = new XMLHttpRequest();
  $('clipUpBar').hidden = false; $('clipUpFill').style.width = '0%'; $('clipUpMsg').textContent = 'Adding ' + f.name + '...'; $('clipFile').disabled = true;
  xhr.upload.onprogress = e => { if (e.lengthComputable) { const p = Math.round(100 * e.loaded / e.total); $('clipUpFill').style.width = p + '%'; $('clipUpMsg').textContent = `Adding ${f.name}... ${p}%`; } };
  xhr.onloadend = () => {
    $('clipFile').disabled = false; $('clipFile').value = ''; $('clipUpBar').hidden = true;
    let r = {};
    try { r = JSON.parse(xhr.responseText); } catch (e) { r = {error: "Couldn't add that video. Is Shorts Maker still open?"}; }
    if (r.error) { $('clipUpMsg').textContent = ''; setError(r.error); return; }
    setError(''); $('clipUpMsg').textContent = 'Added. Now find the best moments.';
    clipId = r.source.id; clipPicks = new Set(); clipTitles = {}; loadClips();
  };
  xhr.open('POST', '/api/clips/upload?name=' + encodeURIComponent(f.name));
  xhr.send(f);
};
$('clipLinkGo').onclick = async () => {
  setError('');
  const url = $('clipLink').value.trim();
  if (!url) { setError('Paste a link first.'); return; }
  if (!$('clipRights').checked) { setError('Tick the box to confirm you made this video or have permission to clip it.'); return; }
  const res = await api('/api/clips/link', {url, rights: true});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Opening the link...');
  window.scrollTo({top: 0, behavior: 'smooth'});
};
$('clipFind').onclick = async () => {
  setError('');
  if (!clipId) { setError('Add a video first.'); return; }
  if (!$('clipRights').checked) { setError('Tick the box to confirm you made this video or have permission to clip it.'); return; }
  const res = await api('/api/clips/find', {id: clipId, rights: true, count: +$('clipCount').value, length: $('clipLength').value, quality: $('clipQuality').value});
  if (res.error) { setError(res.error); return; }
  clipPicks = new Set();
  watch(res.id, 'Getting ready to listen...');
  window.scrollTo({top: 0, behavior: 'smooth'});
};
$('clipMake').onclick = async () => {
  setError(''); $('clipDone').hidden = true;
  if (!clipPicks.size) { setError('Tick at least one moment.'); return; }
  if (!$('clipRights').checked) { setError('Tick the box in step 1 to confirm you made this video or have permission to clip it.'); return; }
  const res = await api('/api/clips/make', {id: clipId, rights: true, picks: [...clipPicks], titles: clipTitles, layout: $('clipLayout').value,
    captions: $('clipCaptions').checked, title: $('clipTitle').checked, district: $('clipSend').value});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Making your clips...'); waitingPhone();
  window.scrollTo({top: 0, behavior: 'smooth'});
};

// ------------------------------------------------------------ shape drops
let shapeOpts = null;
async function loadShapes() {
  const d = await api('/api/shapes');
  if (d.error) { setError(d.error); return; }
  $('shapeSetup').hidden = !!(d.status && d.status.ready);
  if (shapeOpts) return;
  shapeOpts = d;
  const tick = (box, key, label, sw) => {
    const cb = el('input', {type: 'checkbox', value: key}); cb.checked = true;
    box.append(el('label', {class: 'check'}, cb, sw || '', label));
  };
  d.shapes.forEach(([k, n]) => tick($('shapeShapes'), k, n));
  d.palettes.forEach(([k, n, bg, wire]) => tick($('shapePalettes'), k, n,
    el('span', {style: `display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:4px;vertical-align:-2px;background:linear-gradient(135deg,${bg} 55%,${wire} 55%)`})));
  d.qualities.forEach(([k, n]) => $('shapeQuality').append(el('option', {value: k}, n)));
  $('shapeQuality').value = 'hd';
  d.districts.forEach(([k, n]) => $('shapeSend').append(el('option', {value: k}, 'Send to ' + n + "'s Publisher")));
}
const ticked = id => [...$(id).querySelectorAll('input:checked')].map(x => x.value);
$('shapeCheckBtn').onclick = () => loadShapes();
$('shapeSetupBtn').onclick = async () => {
  const res = await api('/api/shapes/setup', {});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Getting Shape Drops ready...');
};
$('shapeMake').onclick = async () => {
  setError(''); $('shapeDone').hidden = true;
  const shapes = ticked('shapeShapes'), palettes = ticked('shapePalettes');
  if (!shapes.length || !palettes.length) { setError('Tick at least one shape and one colour.'); return; }
  const res = await api('/api/shapes/make', {count: +$('shapeCount').value, shapes, palettes, quality: $('shapeQuality').value, district: $('shapeSend').value});
  if (res.error) { setError(res.error); return; }
  watch(res.id, 'Making your Shape Drops...'); waitingPhone();
  window.scrollTo({top: 0, behavior: 'smooth'});
};

// ------------------------------------------------------------ agent town
let townTimer = null, townState = null, townBuilt = false, townProducts = [], townFormats = [];
const STATIONS = {scout: [9, 30, '🛰️'], writer: [25, 66, '✍️'], director: [42, 28, '🎬'], editor: [58, 66, '🎞️'], publisher: [75, 30, '🚀'], grower: [91, 66, '📈']};
const ROLE_ACT = {scout: 'is scouting', writer: 'is writing', director: 'is directing', editor: 'is editing', publisher: 'is publishing', grower: 'is planning growth'};
const fmtWhen = ts => ts ? new Date(ts * 1000).toLocaleString([], {weekday: 'short', hour: 'numeric', minute: '2-digit'}) : '';
const num = n => (n || 0).toLocaleString();
function robot() {
  const s = 'http://www.w3.org/2000/svg', svg = document.createElementNS(s, 'svg');
  svg.setAttribute('viewBox', '0 0 30 34');
  svg.innerHTML = '<line x1="15" y1="1" x2="15" y2="6" stroke="currentColor" stroke-width="1.5"/><circle cx="15" cy="2" r="2" fill="var(--c)"/>' +
    '<rect x="3" y="6" width="24" height="17" rx="7" fill="#e9edff"/><rect x="6" y="10" width="18" height="8" rx="4" fill="#0a0e24"/>' +
    '<circle cx="11" cy="14" r="2" fill="var(--c)"/><circle cx="19" cy="14" r="2" fill="var(--c)"/>' +
    '<rect x="8" y="24" width="14" height="9" rx="4" fill="#c9d1f5"/><rect x="12" y="27" width="6" height="2" rx="1" fill="var(--c)"/>';
  svg.style.color = '#e9edff';
  return svg;
}
function routePath() {
  const pts = Object.values(STATIONS).map(([x, y]) => [x, y * 0.625]);
  let d = `M${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) { const [a, b] = pts[i - 1], [c, e] = pts[i]; d += ` C${(a + c) / 2} ${b},${(a + c) / 2} ${e},${c} ${e}`; }
  return d;
}
function cityHint() {
  const c = $('city');
  $('cityHint').classList.toggle('on', c.scrollWidth > c.clientWidth + 4);
  $('cityL').disabled = c.scrollLeft < 4;
  $('cityR').disabled = c.scrollLeft + c.clientWidth > c.scrollWidth - 4;
}
$('city').addEventListener('scroll', cityHint, {passive: true});
window.addEventListener('resize', cityHint);
$('cityL').onclick = () => $('city').scrollBy({left: -$('city').clientWidth * 0.8, behavior: 'smooth'});
$('cityR').onclick = () => $('city').scrollBy({left: $('city').clientWidth * 0.8, behavior: 'smooth'});
function buildDistrict(d) {
  const box = el('div', {class: 'district ' + d.key, id: 'd-' + d.key});
  const auto = el('input', {type: 'checkbox', 'aria-label': 'Autopilot for ' + d.name});
  auto.onchange = () => api('/api/town/settings', {district: d.key, autopilot: auto.checked}).then(loadTown);
  box.append(el('div', {class: 'dhead'},
    el('div', {}, el('h2', {}, d.name), el('div', {class: 't'}, d.tagline), el('div', {class: 'handle'}),
      el('label', {class: 'switch'}, auto, el('span', {}, 'Autopilot'))),
    el('div', {class: 'count'}, el('b', {class: 'today'}, '0'), el('span', {class: 'quota'}, 'made today'),
      el('div', {class: 'stats'}, el('span', {}, el('b', {class: 'fol'}, '0'), ' new followers'), el('span', {}, el('b', {class: 'vws'}, '0'), ' views')))));
  const plot = el('div', {class: 'plot'}, el('div', {class: 'sky'}), el('div', {class: 'skyline'}), el('div', {class: 'floor'}));
  const sk = plot.querySelector('.skyline');
  for (let i = 0; i < 26; i++) { const b = el('i'); b.style.height = (25 + ((i * 37) % 70)) + '%'; sk.append(b); }
  const svgNS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('class', 'route'); svg.setAttribute('viewBox', '0 0 100 62.5'); svg.setAttribute('preserveAspectRatio', 'none');
  const path = document.createElementNS(svgNS, 'path'); path.setAttribute('d', routePath()); svg.append(path); plot.append(svg);
  d.agents.forEach(a => {
    const [x, y, icon] = STATIONS[a.role];
    plot.append(el('div', {class: 'station', 'data-role': a.role, style: `left:${x}%;top:${y}%`},
      el('div', {class: 'bldg', title: a.does}, icon), el('div', {class: 'lbl'}, a.role_name)));
    const ag = el('div', {class: 'agent idle', 'data-role': a.role, title: a.name + ' · ' + a.does}, robot(), el('span', {class: 'nm'}, a.name));
    plot.append(ag);
  });
  box.append(plot);
  const order = el('div', {class: 'order'});
  if (d.key === 'whatif') {
    const inp = el('input', {placeholder: 'What if the Moon disappeared?', maxlength: '200', 'aria-label': 'What if idea'});
    const go = el('button', {class: 'ghost', type: 'button'}, 'Order video');
    go.onclick = async () => { const r = await api('/api/town/order', {district: 'whatif', idea: inp.value}); if (r.error) setError(r.error); else { inp.value = ''; setError(''); loadTown(); } };
    order.append(inp, go);
  } else {
    const sel = el('select', {class: 'prodsel', 'aria-label': 'Product'});
    const fmt = el('select', {class: 'fmtsel', 'aria-label': 'Video style'});
    const go = el('button', {class: 'ghost', type: 'button'}, 'Order video');
    go.onclick = async () => { const r = await api('/api/town/order', {district: 'shop', product_id: sel.value, format: fmt.value}); if (r.error) setError(r.error); else { setError(''); loadTown(); } };
    order.append(sel, fmt, go);
  }
  const per = el('input', {type: 'number', class: 'perday', min: '1', max: '12', 'aria-label': 'Videos per day'});
  per.onchange = () => api('/api/town/settings', {district: d.key, per_day: +per.value}).then(loadTown);
  const set = el('div', {class: 'dset'}, el('span', {}, 'Up to'), per, el('span', {}, 'videos a day on autopilot'));
  if (d.key === 'whatif') {
    const niche = el('input', {class: 'niche', placeholder: 'Niche', maxlength: '120', style: 'flex:1;min-width:160px', 'aria-label': 'Niche'});
    niche.onchange = () => api('/api/town/settings', {district: 'whatif', niche: niche.value}).then(loadTown);
    set.append(el('span', {}, 'about'), niche);
  }
  box.append(el('div', {class: 'dbody'},
    el('div', {}, el('div', {class: 'lab'}, 'Order a video'), order),
    el('div', {}, el('div', {class: 'lab'}, 'Waiting in line'), el('div', {class: 'queue'})),
    el('div', {}, el('div', {class: 'lab'}, 'Posting plan from the growth agent'), el('div', {class: 'made'})),
    set, growthSet(d)));
  return box;
}
function creatorPicker(key) {
  const face = el('div', {class: 'face'}, '🙂');
  const show = url => { face.innerHTML = ''; face.append(el('img', {src: url, alt: 'Creator photo'})); };
  if (cfg.creators && cfg.creators[key]) show(`/creator/${key}.jpg?t=${Date.now()}`);
  const inp = el('input', {type: 'file', accept: 'image/*'});
  inp.onchange = async () => {
    const f = inp.files[0]; if (!f) return;
    const data = await shrink(f); if (!data) { setError("That file isn't a photo."); return; }
    const r = await api('/api/creator', {district: key, image: data});
    if (r.error) setError(r.error); else { show(r.url); cfg.creators = Object.assign({}, cfg.creators, {[key]: true}); }
  };
  return el('div', {class: 'creator'}, face, el('label', {class: 'ghost'}, inp, 'Creator photo'));
}
function growthSet(d) {
  const acct = el('input', {class: 'acct', placeholder: '@youraccount', maxlength: '25', style: 'width:150px', 'aria-label': 'TikTok account'});
  acct.onchange = () => api('/api/town/settings', {district: d.key, account: acct.value}).then(loadTown);
  const times = el('input', {class: 'times', placeholder: '11:00, 15:00, 19:00', maxlength: '60', style: 'flex:1;min-width:150px', 'aria-label': 'Posting times'});
  times.onchange = () => api('/api/town/settings', {district: d.key, post_times: times.value}).then(loadTown);
  const ugcSel = el('select', {class: 'ugcsel', 'aria-label': 'AI creator hook'});
  ugcSel.innerHTML = '<option value="off">Off</option><option value="free">Free creator</option><option value="higgsfield">Higgsfield creator (credits)</option>';
  ugcSel.onchange = () => api('/api/town/settings', {district: d.key, ugc: ugcSel.value}).then(loadTown);
  return el('div', {style: 'display:grid;gap:10px'},
    el('div', {class: 'tt'}),
    el('div', {class: 'dset'}, el('span', {}, 'TikTok account'), acct, el('span', {}, 'posts at'), times),
    el('div', {class: 'dset'}, el('span', {}, 'AI creator hook'), ugcSel, creatorPicker(d.key)));
}
function renderTikTok(box, d, ready) {
  const t = box.querySelector('.tt'); const key = JSON.stringify([d.tiktok, d.settings.auto_send, ready]);
  if (t.dataset.k === key) return; t.dataset.k = key; t.innerHTML = '';
  if (d.tiktok && d.tiktok.connected) {
    const auto = el('input', {type: 'checkbox', style: 'width:auto'}); auto.checked = d.settings.auto_send !== false;
    auto.onchange = () => api('/api/town/settings', {district: d.key, auto_send: auto.checked}).then(loadTown);
    const off = miniBtn('Disconnect', async () => { await api('/api/tiktok/disconnect', {district: d.key}); loadTown(); });
    t.append(el('span', {}, '✅ TikTok connected', d.tiktok.name ? el('b', {}, ' · ' + d.tiktok.name) : ''), off,
      el('label', {class: 'check', style: 'margin:0'}, auto, 'Send each video to my TikTok drafts at its posting time'));
  } else {
    t.append(el('a', {class: 'ghost', href: '/tiktok/connect?district=' + d.key}, 'Connect TikTok'),
      el('span', {}, ready ? 'Videos go to your TikTok drafts at their posting time; you tap Post.' : 'First add your TikTok app in Settings (steps are there).'));
  }
}
function planItem(v, connected) {
  const det = el('details', {class: 'plan', 'data-name': v.name});
  const st = v.status === 'posted' ? el('span', {class: 'chipx posted'}, 'posted')
    : v.status === 'sent' ? el('span', {class: 'chipx sent'}, 'in your drafts')
    : el('span', {class: 'chipx time'}, v.post_at ? 'post ' + fmtWhen(v.post_at) : 'ready');
  det.append(el('summary', {}, el('span', {title: v.title}, v.title), st));
  const views = el('input', {type: 'number', min: '0', placeholder: 'Views', 'aria-label': 'Views'});
  const fol = el('input', {type: 'number', min: '0', placeholder: 'Followers', 'aria-label': 'New followers'});
  if (v.stats && v.stats.views != null) views.value = v.stats.views;
  if (v.stats && v.stats.followers != null) fol.value = v.stats.followers;
  const save = miniBtn('Save numbers', async () => { const r = await api('/api/town/stats', {name: v.name, views: views.value, followers: fol.value});
    if (r.error) setError(r.error); else loadTown(); });
  const watch = miniBtn('Watch', () => watchVideo(v.name));
  const copy = miniBtn('Copy', () => navigator.clipboard.writeText(v.pinned || ''));
  const posted = miniBtn(v.status === 'posted' ? 'Mark not posted' : 'Mark posted', async () => {
    await api('/api/town/stats', {name: v.name, posted: v.status !== 'posted'}); loadTown(); });
  const capCopy = miniBtn('Copy caption', () => navigator.clipboard.writeText(v.caption || v.title));
  const send = connected && v.status === 'ready' ? miniBtn('Send to TikTok drafts now', async () => {
    const r = await api('/api/tiktok/send', {name: v.name}); if (r.error) setError(r.error); else { setError(''); loadTown(); } }) : '';
  const delRow = el('div', {class: 'row'});
  const delIdle = () => { delRow.innerHTML = ''; const b = miniBtn('Delete…', delAsk, false, 'Delete ' + v.title); delRow.append(b); };
  const delDo = async file => {
    if (file && current && current.name === v.name) { $('phone').classList.remove('has'); $('phone').innerHTML = 'Your video will appear here'; $('meta').hidden = true; current = null; await new Promise(r => setTimeout(r, 300)); }
    const r = await api('/api/town/delete_video', {name: v.name, file});
    if (document.activeElement) document.activeElement.blur();   // let the list redraw without it
    if (r.error) setError(r.error); else { setError(''); det.remove(); loadTown(); }
  };
  const delAsk = () => {
    delRow.innerHTML = '';
    const gone = miniBtn('Delete video', () => delDo(true)); gone.classList.add('danger');
    delRow.append(el('span', {class: 'hint', style: 'margin:0;flex-basis:100%'},
      v.status === 'sent' ? 'It stays in your TikTok drafts; delete it there too if you want.' : 'Delete the video for good, or just take it off the posting plan and keep it in the Library?'),
      gone, miniBtn('Only remove from plan', () => delDo(false)), miniBtn('Keep', delIdle));
    gone.focus();   // keeps the town from redrawing this list while you decide
  };
  delIdle();
  det.append(el('div', {class: 'pb'},
    v.status === 'sent' ? el('div', {class: 'pin'}, 'In your TikTok drafts. Open TikTok, tap the notification, paste the caption and post. TikTok deletes drafts after about a day.') : '',
    v.send_error ? el('div', {class: 'pin', style: 'border-color:var(--bad)'}, 'Last try to send failed: ' + v.send_error) : '',
    v.pinned ? el('div', {class: 'pin'}, el('b', {}, 'Pinned comment: '), v.pinned, ' ', copy) : '',
    el('div', {class: 'row'}, watch, capCopy, send, posted),
    el('div', {class: 'row'}, views, fol, save),
    el('div', {class: 'hint', style: 'margin:0'}, 'Add the numbers from TikTok a day or two after posting. The growth agent orders a follow-up for hits and steers the scout toward what works.'),
    delRow));
  return det;
}
function placeAgents(box, d) {
  const plot = box.querySelector('.plot');
  d.agents.forEach((a, i) => {
    const ag = plot.querySelector(`.agent[data-role="${a.role}"]`), st = plot.querySelector(`.station[data-role="${a.role}"]`);
    const [x, y] = STATIONS[a.role];
    let px = x, py = y + 12;
    if (a.state === 'idle') { const t = Date.now() / 4000 + i * 1.7; px = x + Math.sin(t) * 5; py = y + 13 + Math.cos(t * 1.3) * 2; }
    if (a.state === 'working') { px = x; py = y + 11; }
    ag.style.left = px + '%'; ag.style.top = py + '%';
    ag.className = 'agent ' + a.state;
    st.classList.toggle('working', a.state === 'working');
    const old = ag.querySelector('.bubble');
    if (a.say) { if (old) old.textContent = a.say; else ag.prepend(el('div', {class: 'bubble'}, a.say)); }
    else if (old) old.remove();
  });
}
async function loadTown() {
  const t = await api('/api/town');
  if (!t.districts) return;
  townState = t;
  const city = $('city');
  if (!townBuilt) { city.innerHTML = ''; t.districts.forEach(d => city.append(buildDistrict(d))); townBuilt = true; setTimeout(cityHint, 50); }
  if (!townProducts.length || Math.random() < 0.1) townProducts = ((await api('/api/shop/products')).items) || [];
  if (!townFormats.length) townFormats = ((await api('/api/shop/options')).formats) || [];
  t.districts.forEach(d => {
    const box = $('d-' + d.key);
    box.classList.toggle('busy', d.busy);
    const auto = box.querySelector('.switch input'); if (document.activeElement !== auto) auto.checked = d.settings.autopilot;
    box.querySelector('.today').textContent = d.made_today;
    box.querySelector('.quota').textContent = `of ${d.settings.per_day} today`;
    const per = box.querySelector('.perday'); if (document.activeElement !== per) per.value = d.settings.per_day;
    const niche = box.querySelector('.niche'); if (niche && document.activeElement !== niche) niche.value = d.settings.niche || '';
    const q = box.querySelector('.queue'); q.innerHTML = '';
    if (!d.queue.length) q.append(el('div', {class: 'hint', style: 'margin:0'}, d.settings.autopilot ? 'The scout will find the next one.' : 'Nothing waiting.'));
    d.queue.forEach(o => { const x = el('button', {type: 'button', 'aria-label': 'Remove'}, '✕');
      x.onclick = () => api('/api/town/remove', {id: o.id}).then(loadTown);
      q.append(el('div', {class: 'qi'}, el('em', {}, o.by || 'auto'), el('span', {title: o.label}, o.label), x)); });
    const m = box.querySelector('.made');
    if (!m.contains(document.activeElement)) {   // don't redraw while you're typing numbers in
      const open = new Set([...m.querySelectorAll('details[open]')].map(x => x.dataset.name));
      m.innerHTML = '';
      if (!d.made.length) m.append(el('div', {class: 'hint', style: 'margin:0'}, 'No videos yet.'));
      d.made.forEach(v => { const it = planItem(v, d.tiktok && d.tiktok.connected); if (open.has(v.name)) it.open = true; m.append(it); });
    }
    box.querySelector('.handle').textContent = (d.settings.account || 'Set this district\'s TikTok account below') +
      (d.tiktok_followers != null ? ` · ${num(d.tiktok_followers)} followers` + (d.tiktok_followers < 1000 ? ` (${num(1000 - d.tiktok_followers)} to go for TikTok Shop)` : ' · TikTok Shop unlocked') : '');
    box.querySelector('.fol').textContent = num(d.followers); box.querySelector('.vws').textContent = num(d.views);
    const acct = box.querySelector('.acct'); if (document.activeElement !== acct) acct.value = d.settings.account || '';
    const times = box.querySelector('.times'); if (document.activeElement !== times) times.value = d.settings.post_times || '';
    renderTikTok(box, d, t.tiktok_ready);
    const us = box.querySelector('.ugcsel'); if (document.activeElement !== us) us.value = d.settings.ugc || 'off';
    if (d.key === 'shop') {
      const sel = box.querySelector('.prodsel'), fmt = box.querySelector('.fmtsel');
      if (document.activeElement !== sel) { const keep = sel.value;
        sel.innerHTML = townProducts.length ? townProducts.map(p => `<option value="${p.id}"></option>`).join('') : '<option value="">Add a product on the TikTok Shop tab</option>';
        [...sel.options].forEach((o, i) => { if (townProducts[i]) o.textContent = townProducts[i].name; });
        if (keep) sel.value = keep; }
      if (!fmt.options.length && townFormats.length) fmt.innerHTML = townFormats.map(f => `<option value="${f.key}">${f.name}</option>`).join('');
    }
    placeAgents(box, d);
  });
  const live = t.live, bar = $('townbar');
  bar.classList.toggle('on', !!live.district);
  const dname = live.district ? t.districts.find(d => d.key === live.district) : null;
  if (dname) {
    const ag = dname.agents.find(a => a.role === live.role) || {};
    $('townTxt').innerHTML = '';
    $('townTxt').append(el('b', {}, `${ag.name || 'An agent'} ${ROLE_ACT[live.role] || 'is working'}`), ` in ${dname.name}`, live.order ? ` · ${live.order}` : '');
    $('townFill').style.width = (live.pct || 0) + '%';
  } else {
    const anyAuto = t.districts.some(d => d.settings.autopilot);
    $('townTxt').textContent = anyAuto ? 'Autopilot is on. The agents are taking a short break between videos.' : 'The town is quiet. Switch on autopilot or order a video.';
    $('townFill').style.width = '0';
  }
  const feed = $('feed');
  if (t.log.length) {
    feed.innerHTML = '';
    t.log.forEach(e => {
      const msg = el('span', {}, e.text);
      if (e.video) { const a = el('a', {}, ' Watch'); a.onclick = () => watchVideo(e.video); msg.append(a); }
      feed.append(el('div', {class: 'fe ' + e.district}, el('time', {}, new Date(e.t * 1000).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'})), el('i'), msg));
    });
  }
}
async function watchVideo(name) {
  openTab('library');
  const items = await api('/api/videos');
  const it = Array.isArray(items) ? items.find(x => x.name === name) : null;
  if (it) show(it.name, it.title, it.desc || ''); else setError('That video is no longer in your library.');
}

// ------------------------------------------------------------ live updates
// The app updates itself while it's open. When it restarts with a new version, this page refreshes on its own
// (or asks first if you're in the middle of typing or making a video).
let myBuild = null, offlineSince = 0;
function busyTyping() {
  const a = document.activeElement;
  return (a && /INPUT|TEXTAREA|SELECT/.test(a.tagName) && a.type !== 'checkbox') || !!timer || ($('editor') && !$('editor').hidden);
}
function updBanner(text, spin, btn) {
  $('upd').hidden = !text; $('updTxt').textContent = text || '';
  $('upd').querySelector('.spin').hidden = !spin; $('updBtn').hidden = !btn;
}
$('updBtn').onclick = () => location.reload();
async function ping() {
  let p;
  try {
    const r = await fetch('/api/ping', {cache: 'no-store'});
    if (!r.ok) { if (myBuild) location.reload(); return; }   // a very different version answered: just reload
    p = await r.json();
  }
  catch (e) { if (!offlineSince) offlineSince = Date.now();
    if (Date.now() - offlineSince > 3000) updBanner('Restarting with the new version...', true, false); return; }
  offlineSince = 0;
  const st = (p.update || {}).state;
  if (myBuild && p.build !== myBuild) {
    if (busyTyping()) updBanner('Shorts Maker was updated. Refresh when you are ready.', false, true);
    else { updBanner('Updated! Refreshing...', true, false); setTimeout(() => location.reload(), 600); }
    return;
  }
  myBuild = myBuild || p.build;
  if (st === 'waiting' || st === 'installing' || st === 'restarting') updBanner(p.update.message, true, false);
  else if ($('updTxt').textContent && !$('updBtn').offsetParent) updBanner('');
  $('updInfo').textContent = (p.live_updates
    ? `Updates install by themselves while the app is open (checks every ${Math.round(p.every / 60)} min). `
    : 'Live updates are off because the app was started without its launcher. ') +
    (p.build && !p.build.startsWith('local') ? `Version ${p.build.slice(0, 7)}.` : '');
  $('updMsg').textContent = (p.update || {}).message || '';
}
$('updCheck').onclick = async () => { $('updMsg').textContent = 'Checking...'; await api('/api/update/check', {}); setTimeout(ping, 2500); };
setInterval(ping, 4000); ping();

// ------------------------------------------------------------ start
(async () => {
  await loadOptions();
  await loadSettings();
  loadUnfinished(); loadVideos();
  const h = (location.hash || '').slice(1);
  openTab(['town', 'create', 'shop', 'clips', 'shapes', 'series', 'library', 'settings'].includes(h) ? h : 'town');
})();
</script>
</body>
</html>
"""
