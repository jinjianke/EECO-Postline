/* 后端代理 DeepSeek 官方 API，密钥只在服务器本地读取。 */
(() => {
"use strict";
const $ = id => document.getElementById(id);
// 同步控件位置，兼容服务尚未重新加载的旧页面模板。
const modelControl = $("model-select").closest(".model-control");
document.querySelector(".web-toggle").before(modelControl);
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
    node.querySelectorAll("a").forEach(a=>{
        if(a.getAttribute("href")?.startsWith("#sources-")){
            a.addEventListener("click",event=>{
                const target=document.getElementById(a.getAttribute("href").slice(1));
                if(target){event.preventDefault();target.open=true;target.scrollIntoView({block:"nearest"});}
            });
        } else {a.target="_blank";a.rel="noopener noreferrer";}
    });
}
function el(tag,text,cls) {
    const node=document.createElement(tag);
    if(text!==undefined) node.textContent=text;
    if(cls) node.className=cls;
    return node;
}
let db,sessions=[],currentId,pending=[],active=null,saving=Promise.resolve();
const drafts=new Map();
let apiReady=false, models=[], defaultModel="deepseek-flash", agentStates={};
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
    $("model-select").value=current().model;
    $("web-search").checked=Boolean(current().webSearch);
    history(); render(); previews(); controls();
}
function newChat() {
    const session={id:crypto.randomUUID(),title:"新对话",model:defaultModel,webSearch:false,messages:[],updated:Date.now()};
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
function updateAgent(answer,event) {
    if(event.type==="context") {answer.server_tool_calls=event.server_tool_calls;return;}
    if(event.type==="sources") {
        answer.sources=event.sources.filter(source=>{
            try {return ["http:","https:"].includes(new URL(source.url).protocol);}catch{return false;}
        });
        return;
    }
    const spec=agentStates[event.state];
    if(event.type!=="agent_status"||!spec?.implemented)return;
    answer.steps ||= [];
    for(const step of answer.steps) {
        if(step.phase==="running" && ((event.phase==="running"&&step.step_id!==event.step_id&&["submitting","waiting","generating"].includes(step.state))||
            ["completed","failed","stopped"].includes(event.state))) {
            step.phase=["failed","stopped"].includes(event.state)?event.state:"completed";
        }
    }
    const step=answer.steps.find(step=>step.step_id===event.step_id);
    if(step)Object.assign(step,event);
    else answer.steps.push({...event});
    const running=answer.steps.findLast(step=>step.phase==="running");
    answer.runState=running?.state||(answer.pending&&event.phase!=="running"?"waiting":event.state);
}
function agentElements(article,message) {
    if(message.runState) {
        const spec=agentStates[message.runState];
        const running=Boolean(message.pending)&&!message.error&&!message.stopped;
        const status=el("div",spec?.label||"","agent-status"+(running?" is-running":""));
        status.setAttribute("role","status");
        article.append(status);
    }
    if(message.steps?.length) {
        const details=el("details",undefined,"agent-steps");
        details.append(el("summary","运行过程（"+message.steps.length+"）"));
        const list=el("ol");
        const phases={running:"进行中",completed:"完成",failed:"失败",stopped:"停止"};
        for(const step of message.steps) {
            const label=agentStates[step.state]?.label||step.state;
            const terminal=["completed","failed","stopped"].includes(step.state);
            const row=el("li",terminal?label:(step.phase==="running"?label:label.replace(/^正在/,""))+" · "+(phases[step.phase]||step.phase));
            row.dataset.phase=step.phase;
            if(step.detail)row.append(el("span",step.detail,"agent-step-detail"));
            list.append(row);
        }
        details.append(list);article.append(details);
    }
}
function render() {
    const session=current();
    $("empty-chat").hidden=Boolean(session.messages.length);
    $("messages").replaceChildren();
    for(let i=0;i<session.messages.length;i++) {
        const message=session.messages[i];
        const article=el("article",undefined,"message "+message.role);
        article.append(el("div",message.role==="user"?"你":message.demo?"EecoBot · 历史演示":("EecoBot · "+(models.find(m=>m.id===message.model)?.name||message.model||"DeepSeek")),"message-header"));
        if(message.role==="assistant")agentElements(article,message);
        const body=el("div",undefined,"message-content");
        const sourcesId="sources-"+session.id+"-"+i;
        const displayText=(message.text||"").replace(/\[citationurl:\d+\]/g,
            message.sources?.length?"[来源](#"+sourcesId+")":"〔来源〕");
        if(message.role==="assistant") markdown(body,displayText||(active?.sessionId===session.id?"":"未收到回答"));
        else body.textContent=message.text;
        article.append(body);
        for(const image of message.images||[]) article.append(imageNode(image));
        if(message.role==="assistant") {
            if(message.sources?.length) {
                const details=el("details",undefined,"answer-sources");details.open=true;details.id=sourcesId;
                details.append(el("summary","参考来源（"+message.sources.length+"）"));
                const list=el("ol");
                for(const source of message.sources) {
                    let url;try{url=new URL(source.url);}catch{continue;}
                    if(!["https:","http:"].includes(url.protocol))continue;
                    const row=el("li"),link=el("a",source.title||url.hostname);
                    link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";
                    row.append(link);list.append(row);
                }
                details.append(list);article.append(details);
            }
            const actions=el("div",undefined,"message-actions");
            const copy=el("button","复制");copy.type="button";
            copy.addEventListener("click",async()=>{
                try { await navigator.clipboard.writeText((message.text||"").replace(/\[citationurl:\d+\]/g,"〔来源〕")+(message.sources?.length?"\n\n参考来源：\n"+message.sources.map(source=>source.title+" "+source.url).join("\n"):""));copy.textContent="已复制"; }
                catch { notice("复制失败，请选中文字后复制。"); }
            });
            actions.append(copy);
            if(i===session.messages.length-1&&!active) {
                const retry=el("button","重新回答");retry.type="button";
                retry.addEventListener("click",()=>{session.messages.pop();generate(session);});
                actions.append(retry);
            }
            if(message.stopped) actions.append(el("span","已停止"));
            if(message.error) actions.append(el("span",message.error));
            article.append(actions);
        }
        $("messages").append(article);
    }
}
function controls() {
    const busy=Boolean(active);
    $("send-message").hidden=busy;$("stop-message").hidden=!busy;
    $("send-message").disabled=!current()||!apiReady||(!pending.length&&!$("chat-input").value.trim());
    $("model-select").disabled=busy;
    const supportsWeb=models.find(model=>model.id===current()?.model)?.web_search;
    $("web-search").disabled=busy||!supportsWeb;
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
async function refreshConfig() {
    try {
        const response=await fetch("/api/eecobot/config",{cache:"no-store"});
        if(!response.ok) throw new Error("读取配置失败，请确认本地服务正在运行。");
        const config=await response.json();
        models=config.models;defaultModel=config.default_model;agentStates=config.agent_states||{};
        apiReady=config.ready;
        notice(config.message||"");
        for(const session of sessions) {
            if(!models.some(m=>m.id===session.model))session.model=defaultModel;
        }
        if(current())$("model-select").value=current().model;
    } catch(error) {
        apiReady=false;
        notice(error.message);
    }
    controls();
}
window.EecoBotTransport={
    async *reply(messages,{signal,model,webSearch,onEvent=()=>{}}) {
        onEvent({type:"agent_status",state:"waiting",step_id:"request",phase:"running"});
        const response=await fetch("/api/eecobot/chat",{
            method:"POST",headers:{"Content-Type":"application/json"},signal,
            body:JSON.stringify({model,web_search:Boolean(webSearch),messages:messages.filter(m=>!m.demo&&!m.error&&!m.stopped)
                .map(m=>({role:m.role,text:m.text,images:m.images||[],server_tool_calls:m.server_tool_calls}))})
        });
        if(!response.ok) {
            let message="问答请求失败，请稍后重试。";
            try {message=(await response.json()).error||message;}catch{}
            throw new Error(message);
        }
        if(!response.body)throw new Error("浏览器无法读取流式回答。");
        const reader=response.body.getReader(),decoder=new TextDecoder();
        let buffer="",done=false;
        try {
            while(!done) {
                const result=await reader.read();
                buffer+=decoder.decode(result.value||new Uint8Array(),{stream:!result.done}).replace(/\r/g,"");
                let end;
                while((end=buffer.indexOf("\n\n"))!==-1) {
                    const frame=buffer.slice(0,end);buffer=buffer.slice(end+2);
                    const data=frame.split("\n").filter(line=>line.startsWith("data:")).map(line=>line.slice(5).trimStart()).join("\n");
                    if(!data)continue;
                    const event=JSON.parse(data);
                    if(event.type==="error")throw new Error(event.message);
                    if(["agent_status","sources","context"].includes(event.type))onEvent(event);
                    if(event.type==="delta")yield event.text;
                    if(event.type==="done") {
                        done=true;
                        if(event.finish_reason==="length")notice("回答达到长度上限，可以继续追问。");
                    }
                }
                if(result.done)break;
            }
            if(!done&&!signal.aborted)throw new Error("回答连接意外中断，可重新回答。");
        } finally {
            try {await reader.cancel();}catch{}
            reader.releaseLock();
        }
    }
};
async function generate(session) {
    if(active)return;
    if(!apiReady){notice("请先完成 DeepSeek 本地配置，再刷新页面。");return;}
    const request={sessionId:session.id,controller:new AbortController()};
    active=request;const context=structuredClone(session.messages);
    const answer={role:"assistant",text:"",model:session.model,pending:true,webSearch:Boolean(session.webSearch)};
    updateAgent(answer,{type:"agent_status",state:"submitting",step_id:"submit",phase:"running"});
    const onEvent=event=>{
        updateAgent(answer,event);
        if(currentId===session.id)render();
    };
    session.messages.push(answer);save(session);controls();render();
    try {
        for await(const chunk of window.EecoBotTransport.reply(context,{signal:request.controller.signal,model:session.model,webSearch:answer.webSearch,onEvent})) {
            if(request.controller.signal.aborted)break;
            answer.text+=chunk;
            if(currentId===session.id) {
                const nearBottom=$("chat-scroll").scrollHeight-$("chat-scroll").scrollTop-$("chat-scroll").clientHeight<160;
                render();if(nearBottom)$("chat-scroll").scrollTop=$("chat-scroll").scrollHeight;
            }
        }
        if(request.controller.signal.aborted)answer.stopped=true;
    } catch(error) {
        if(request.controller.signal.aborted)answer.stopped=true;
        else {answer.error=error.message||"回复生成失败，请稍后重新回答。";notice(answer.error);}
    }
    finally {
        active=null;answer.pending=false;
        updateAgent(answer,{type:"agent_status",state:answer.stopped?"stopped":answer.error?"failed":"completed",
            step_id:"result",phase:answer.stopped?"stopped":answer.error?"failed":"completed"});
        save(session);render();history();controls();
        $("screen-reader-status").textContent=answer.stopped?"生成已停止":answer.error?"回答生成失败":"回答已完成";
    }
}
$("chat-form").addEventListener("submit",event=>{
    event.preventDefault();if(active||!apiReady)return;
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
$("model-select").addEventListener("change",()=>{
    if(active)return;
    current().model=$("model-select").value;
    if(!models.find(m=>m.id===current().model)?.web_search) {
        current().webSearch=false;$("web-search").checked=false;
    }
    save(current());notice("");controls();
});
$("web-search").addEventListener("change",()=>{
    if(active)return;
    current().webSearch=$("web-search").checked;save(current());
});
$("history-toggle").addEventListener("click",()=>{
    const open=$("chat-sidebar").classList.toggle("is-open");$("history-toggle").setAttribute("aria-expanded",String(open));
});
$("image-preview").querySelector("button").addEventListener("click",()=>$("image-preview").close());
document.querySelectorAll("[data-example]").forEach(button=>button.addEventListener("click",()=>{
    $("chat-input").value=button.querySelector("span").textContent;controls();$("chat-input").focus();
}));
window.addEventListener("beforeunload",event=>{if(active){event.preventDefault();event.returnValue="";}});
(async()=>{
    await refreshConfig();
    try {
        db=await openDB();sessions=await transact("readonly",store=>store.getAll());
        sessions.forEach(session=>{
            const legacy=session.model==="deepseek-demo";
            if(legacy)session.model=defaultModel;
            session.messages.forEach(m=>{
                if(m.role==="assistant"&&legacy)m.demo=true;
                if(m.role==="assistant"&&(m.pending||!m.text)){
                    m.stopped=true;m.pending=false;
                    updateAgent(m,{type:"agent_status",state:"stopped",step_id:"result",phase:"stopped"});
                }
            });
        });
    } catch {notice("当前浏览器不能保存记录，本次会话只保留在内存中。");}
    sessions.length?switchTo([...sessions].sort((a,b)=>b.updated-a.updated)[0].id):newChat();
})();
})();
