/* 演示传输层可替换为后端流式接口，API Key 不进入前端。 */
(() => {
"use strict";
const $ = id => document.getElementById(id);
const md = markdownit({html:false, linkify:true, breaks:true});
function mathHTML(text, display) {
    return katex.renderToString(text, {displayMode:display, throwOnError:false, trust:false, strict:"ignore"});
}
md.inline.ruler.before("escape", "math", (state, silent) => {
    const src = state.src, start = state.pos;
    for (const [open, close, display] of [["$$","$$",true],["\\[","\\]",true],["\\(","\\)",false],["$","$",false]]) {
        if (!src.startsWith(open,start)) continue;
        const end = src.indexOf(close,start+open.length);
        if (end < 0) return false;
        if (!silent) {
            const token = state.push("math","",0);
            token.content = src.slice(start+open.length,end);
            token.meta = {display};
        }
        state.pos = end+close.length;
        return true;
    }
    return false;
});
md.renderer.rules.math = (tokens,i) => mathHTML(tokens[i].content,tokens[i].meta.display);
md.block.ruler.before("fence","math_block",(state,start,end,silent) => {
    const offset = state.bMarks[start]+state.tShift[start];
    const open = state.src.startsWith("$$",offset) ? "$$" : state.src.startsWith("\\[",offset) ? "\\[" : null;
    if (!open) return false;
    const close = open === "$$" ? "$$" : "\\]";
    const at = state.src.indexOf(close,offset+open.length);
    if (at < 0) return false;
    const last = state.src.indexOf("\n",at);
    if (state.src.slice(at+close.length,last<0?undefined:last).trim()) return false;
    let line=start;
    while(line<end && state.eMarks[line]<at+close.length) line++;
    if(!silent) {
        const token=state.push("math_block","",0);
        token.content=state.src.slice(offset+open.length,at);
        state.line=line+1;
    }
    return true;
},{alt:["paragraph"]});
md.renderer.rules.math_block=(tokens,i)=>mathHTML(tokens[i].content,true);
function markdown(node,text) {
    node.innerHTML=DOMPurify.sanitize(md.render(text),{USE_PROFILES:{html:true,svg:true,mathMl:true}});
    node.querySelectorAll("a").forEach(a=>{a.target="_blank";a.rel="noopener noreferrer";});
}
function el(tag,text,cls) {
    const node=document.createElement(tag);
    if(text!==undefined) node.textContent=text;
    if(cls) node.className=cls;
    return node;
}
let db,sessions=[],currentId,pending=[],active=null,saving=Promise.resolve();
const drafts=new Map();
const notice=text=>$("chat-notice").textContent=text;
function openDB() {
    return new Promise((resolve,reject)=>{
        const request=indexedDB.open("eecobot",1);
        request.onupgradeneeded=()=>request.result.createObjectStore("sessions",{keyPath:"id"});
        request.onsuccess=()=>resolve(request.result);
        request.onerror=()=>reject(request.error);
    });
}
function transact(mode,action) {
    return new Promise((resolve,reject)=>{
        const tx=db.transaction("sessions",mode);
        const request=action(tx.objectStore("sessions"));
        tx.oncomplete=()=>resolve(request?.result);
        tx.onerror=()=>reject(tx.error);
        tx.onabort=()=>reject(tx.error);
    });
}
function save(session) {
    session.updated=Date.now();
    if(!db) return;
    const snapshot=structuredClone(session);
    saving=saving.then(()=>transact("readwrite",store=>store.put(snapshot)))
        .catch(()=>notice("记录保存失败，可能存储空间不足。请先复制重要内容。"));
}
const current=()=>sessions.find(s=>s.id===currentId);
function history() {
    $("chat-history").replaceChildren();
    for(const session of [...sessions].sort((a,b)=>b.updated-a.updated)) {
        const row=el("div",undefined,"history-row"+(session.id===currentId?" active":""));
        const open=el("button",session.title,"history-open"); open.type="button";
        open.addEventListener("click",()=>switchTo(session.id));
        const remove=el("button","×","history-delete"); remove.type="button";
        remove.setAttribute("aria-label","删除对话："+session.title);
        remove.addEventListener("click",async()=>{
            if(!confirm("删除这段对话及其中的图片？")) return;
            if(active?.sessionId===session.id) { notice("请先停止生成，再删除这段对话。"); return; }
            if(db) {
                try { await saving; await transact("readwrite",store=>store.delete(session.id)); }
                catch { notice("删除失败，请稍后重试。"); return; }
            }
            sessions=sessions.filter(s=>s.id!==session.id); drafts.delete(session.id);
            if(currentId===session.id) sessions.length?switchTo(sessions[0].id):newChat();
            else history();
        });
        row.append(open,remove); $("chat-history").append(row);
    }
}
function switchTo(id) {
    if(currentId) drafts.set(currentId,{text:$("chat-input").value,images:pending});
    currentId=id; $("chat-input").value=drafts.get(id)?.text||""; pending=drafts.get(id)?.images||[];
    $("chat-sidebar").classList.remove("is-open");
    $("history-toggle").setAttribute("aria-expanded","false");
    $("chat-title").textContent=current().title;
    history(); render(); previews(); controls();
}
function newChat() {
    const session={id:crypto.randomUUID(),title:"新对话",model:"deepseek-demo",messages:[],updated:Date.now()};
    sessions.unshift(session);save(session);switchTo(session.id);$("chat-input").focus();
}
function imageNode(image) {
    const img=el("img",undefined,"message-image");img.src=image.src;img.alt=image.name;
    img.addEventListener("click",()=>{
        $("image-preview").querySelector("img").src=image.src;
        $("image-preview").showModal();
    });
    return img;
}
function render() {
    const session=current();
    $("empty-chat").hidden=Boolean(session.messages.length);
    $("messages").replaceChildren();
    for(let i=0;i<session.messages.length;i++) {
        const message=session.messages[i];
        const article=el("article",undefined,"message "+message.role);
        article.append(el("div",message.role==="user"?"你":"EecoBot · DeepSeek 演示","message-header"));
        const body=el("div",undefined,"message-content");
        if(message.role==="assistant") markdown(body,message.text||"正在生成…");
        else body.textContent=message.text;
        article.append(body);
        for(const image of message.images||[]) article.append(imageNode(image));
        if(message.role==="assistant") {
            const actions=el("div",undefined,"message-actions");
            const copy=el("button","复制");copy.type="button";
            copy.addEventListener("click",async()=>{
                try { await navigator.clipboard.writeText(message.text);copy.textContent="已复制"; }
                catch { notice("复制失败，请选中文字后复制。"); }
            });
            actions.append(copy);
            if(i===session.messages.length-1&&!active) {
                const retry=el("button","重新回答");retry.type="button";
                retry.addEventListener("click",()=>{session.messages.pop();generate(session);});
                actions.append(retry);
            }
            if(message.stopped) actions.append(el("span","已停止"));
            article.append(actions);
        }
        $("messages").append(article);
    }
}
function controls() {
    const busy=Boolean(active);
    $("send-message").hidden=busy;$("stop-message").hidden=!busy;
    $("send-message").disabled=!pending.length&&!$("chat-input").value.trim();
}
function previews() {
    $("pending-images").replaceChildren();
    pending.forEach((image,i)=>{
        const wrapper=el("div",undefined,"pending-image");wrapper.append(imageNode(image));
        const remove=el("button","×");remove.type="button";remove.setAttribute("aria-label","移除图片："+image.name);
        remove.addEventListener("click",()=>{pending.splice(i,1);previews();controls();});
        wrapper.append(remove);$("pending-images").append(wrapper);
    });
}
async function attach(files) {
    for(const file of files) {
        if(pending.length>=4) {notice("每条消息最多添加 4 张图片。");break;}
        if(!["image/jpeg","image/png","image/webp"].includes(file.type)) {notice("请选择 JPG、PNG 或 WebP 图片。");continue;}
        if(file.size>10*1024*1024) {notice("单张图片请小于 10 MB。");continue;}
        try {
            const bitmap=await createImageBitmap(file);
            const scale=Math.min(1,1800/Math.max(bitmap.width,bitmap.height));
            const canvas=document.createElement("canvas");
            canvas.width=Math.max(1,Math.round(bitmap.width*scale));
            canvas.height=Math.max(1,Math.round(bitmap.height*scale));
            canvas.getContext("2d").drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
            pending.push({name:file.name||"粘贴的图片",src:canvas.toDataURL("image/jpeg",.9)});
        } catch {notice("这张图片无法读取，请换一张图片。");}
    }
    previews();controls();
}
const samples={
数学: "## 一元二次方程\n标准形式为 $ax^2+bx+c=0$，其中 $a\\ne 0$。\n### 求根公式\n$$\nx=\\frac{-b\\pm\\sqrt{b^2-4ac}}{2a}\n$$\n例如 $x^2-5x+6=0$，因式分解为 $(x-2)(x-3)=0$，得到 **$x=2$ 或 $x=3$**。\n\n| 判别式 | 实数根 |\n| --- | --- |\n| $\\Delta>0$ | 两个不相等的实数根 |\n| $\\Delta=0$ | 两个相等的实数根 |\n| $\\Delta<0$ | 无实数根 |",
物理: "## 匀加速直线运动\n当加速度保持不变：\n$$v=v_0+at$$\n$$s=v_0t+\\frac{1}{2}at^2$$\n- $v_0$ 是初速度，单位 $\\mathrm{m/s}$。\n- $a$ 是加速度，单位 $\\mathrm{m/s^2}$。\n- $t$ 是时间，单位 $\\mathrm{s}$。\n\n从静止开始，以 $2\\,\\mathrm{m/s^2}$ 加速 $3\\,\\mathrm{s}$，位移为 **$9\\,\\mathrm{m}$**。",
化学: "## 化学式与反应方程式\n水的化学式是 $\\ce{H2O}$，硫酸根离子是 $\\ce{SO4^2-}$。\n### 一个配平示例\n$$\\ce{2H2 + O2 -> 2H2O}$$\n氢原子和氧原子在反应前后数量相等。\n> 配平时调整化学计量数，不能改变物质的化学式。"
};
window.EecoBotTransport={
    async *reply(messages,{signal}) {
        const question=messages.filter(m=>m.role==="user").at(-1);
        const topic=/化学|反应|离子/.test(question.text)?"化学":/物理|速度|运动/.test(question.text)?"物理":"数学";
        const prefix=question.images?.length?
            "> 前端演示：图片已附在消息中，尚未发送给模型，以下为固定渲染示例。\n\n":
            "> 前端演示：以下是固定示例，用于检查排版，不是针对当前问题的模型回答。\n\n";
        const response=prefix+samples[topic];
        for(let i=0;i<response.length;i+=12) {
            if(signal.aborted)return;
            await new Promise(resolve=>setTimeout(resolve,22));
            if(signal.aborted)return;
            yield response.slice(i,i+12);
        }
    }
};
async function generate(session) {
    if(active)return;
    const request={sessionId:session.id,controller:new AbortController()};
    active=request;const context=structuredClone(session.messages);
    const answer={role:"assistant",text:""};
    session.messages.push(answer);save(session);controls();render();
    try {
        for await(const chunk of window.EecoBotTransport.reply(context,{signal:request.controller.signal,model:session.model})) {
            if(request.controller.signal.aborted)break;
            answer.text+=chunk;
            if(currentId===session.id) {
                const nearBottom=$("chat-scroll").scrollHeight-$("chat-scroll").scrollTop-$("chat-scroll").clientHeight<160;
                render();if(nearBottom)$("chat-scroll").scrollTop=$("chat-scroll").scrollHeight;
            }
        }
        if(request.controller.signal.aborted)answer.stopped=true;
    } catch {answer.text+="\n\n回复生成失败，请稍后重新回答。";}
    finally {
        active=null;save(session);render();history();controls();
        $("screen-reader-status").textContent=answer.stopped?"生成已停止":"回答已完成";
    }
}
$("chat-form").addEventListener("submit",event=>{
    event.preventDefault();if(active)return;
    const text=$("chat-input").value.trim();if(!text&&!pending.length)return;
    const session=current();session.messages.push({role:"user",text,images:pending});
    if(session.title==="新对话")session.title=(text||"图片问答").slice(0,24);
    $("chat-title").textContent=session.title;
    $("chat-input").value="";pending=[];drafts.delete(session.id);
    notice("");previews();generate(session);$("chat-scroll").scrollTop=$("chat-scroll").scrollHeight;
});
$("chat-input").addEventListener("input",controls);
$("chat-input").addEventListener("keydown",event=>{
    if(event.key==="Enter"&&!event.shiftKey&&!event.isComposing&&event.keyCode!==229) {
        event.preventDefault();$("chat-form").requestSubmit();
    }
});
$("chat-input").addEventListener("paste",event=>{
    const images=[...event.clipboardData.items].filter(item=>item.type.startsWith("image/")).map(item=>item.getAsFile());
    if(images.length){event.preventDefault();attach(images);}
});
$("image-upload").addEventListener("change",event=>{attach([...event.target.files]);event.target.value="";});
$("stop-message").addEventListener("click",()=>active?.controller.abort());
$("new-chat").addEventListener("click",newChat);
$("history-toggle").addEventListener("click",()=>{
    const open=$("chat-sidebar").classList.toggle("is-open");$("history-toggle").setAttribute("aria-expanded",String(open));
});
$("image-preview").querySelector("button").addEventListener("click",()=>$("image-preview").close());
document.querySelectorAll("[data-example]").forEach(button=>button.addEventListener("click",()=>{
    $("chat-input").value=button.querySelector("span").textContent;controls();$("chat-input").focus();
}));
window.addEventListener("beforeunload",event=>{if(active){event.preventDefault();event.returnValue="";}});
(async()=>{
    try {
        db=await openDB();sessions=await transact("readonly",store=>store.getAll());
        sessions.forEach(session=>session.messages.forEach(m=>{
            if(m.role==="assistant"&&!m.text){m.text="上次生成未完成，可以重新回答。";m.stopped=true;}
        }));
    } catch {notice("当前浏览器不能保存记录，本次会话只保留在内存中。");}
    sessions.length?switchTo([...sessions].sort((a,b)=>b.updated-a.updated)[0].id):newChat();
})();
})();
