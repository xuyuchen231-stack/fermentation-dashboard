{const nav=document.querySelector('.sitebar nav');if(nav){const a=document.createElement('a');a.href='c03-s01/';a.textContent='数据质量';nav.prepend(a)}}
{const nav=document.querySelector('.sitebar nav');if(nav){const a=document.createElement('a');a.href='balanced/';a.textContent='均衡评分';nav.prepend(a)}}
{const nav=document.querySelector('.sitebar nav');if(nav){const a=document.createElement('a');a.href='h3-h5/';a.textContent='H3 与 H5';nav.prepend(a)}}
{const nav=document.querySelector('.sitebar nav');if(nav){const a=document.createElement('a');a.href='ranking-mechanisms/';a.textContent='排名反转原因';nav.prepend(a)}}
{const n=document.querySelector('.sitebar nav');if(n){const a=document.createElement('a');a.href='scoring-design/';a.textContent='四档案评分';n.prepend(a)}}
{const n=document.querySelector('.sitebar nav');if(n){const a=document.createElement('a');a.href='rank-replication/';a.textContent='跨档案复核';n.prepend(a)}}
{const n=document.querySelector('.sitebar nav');if(n){const a=document.createElement('a');a.href='sensor-shift/';a.textContent='F1/F4 复核';n.prepend(a)}}
{const nav=document.querySelector('.sitebar nav');if(nav){const link=document.createElement('a');link.href='reference-density/';link.textContent='评分点与排名';nav.prepend(link)}}
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const data = JSON.parse($("dashboard-data").textContent);
  const fmt = (value,digits=3) => typeof value === "number" ? value.toLocaleString("zh-CN",{maximumFractionDigits:digits}) : (value ?? "");
  const make = (tag,text) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const csv = (filename,headers,rows) => {
    const quote = value => '"' + String(value ?? "").replace(/"/g,'""') + '"';
    const text = "\uFEFF" + [headers,...rows].map(row=>row.map(quote).join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob([text],{type:"text/csv;charset=utf-8"}));
    const a = make("a");
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  };

  const pointSeries = (batch) => data.predictions.rows.filter(r=>r[0] === batch).sort((a,b)=>a[1]-b[1]);
  function chart(rows, target, label, width=620) {
    const compact=width<460;
    const height=compact?182:206,left=compact?42:56,right=15,top=27,bottom=36;
    const cols=target==="dcw"?[4,6,8]:[5,7,9];
    const values=rows.flatMap(r=>cols.map(i=>r[i])).filter(Number.isFinite);
    const rawMax=Math.max(1,...values);
    const rawStep=rawMax/4, order=10**Math.floor(Math.log10(rawStep));
    const step=[1,2,2.5,5,10].map(v=>v*order).find(v=>v>=rawStep) || 10*order;
    const ticks=Math.max(2,Math.ceil(rawMax/step));
    const max=step*ticks;
    const timeMax=Math.max(1,...rows.map(r=>r[1]));
    const x=t=>left + t/timeMax*(width-left-right);
    const y=v=>height-bottom-v/max*(height-top-bottom);
    const ns="http://www.w3.org/2000/svg";
    const node=(tag,attrs,text) => {
      const el=document.createElementNS(ns,tag);
      for (const [key,val] of Object.entries(attrs)) el.setAttribute(key,val);
      if(text!==undefined) el.textContent=text;
      return el;
    };
    const svg=node("svg",{viewBox:`0 0 ${width} ${height}`,role:"img","aria-label":`${rows[0][0]} 的${label}实测和预测曲线`});
    const plotBottom=height-bottom;
    const text=(a,b,t,extra={}) => svg.append(node("text",{x:a,y:b,"font-size":compact?12:15,fill:"#282828",...extra},t));
    text(left,18,label+"（g/L）",{"font-weight":700});
    for(let i=0;i<=ticks;i++){
      const v=i*step;
      svg.append(node("line",{x1:left,x2:width-right,y1:y(v),y2:y(v),stroke:"#d7d7d7"}));
      text(left-8,y(v)+5,fmt(v,1),{"text-anchor":"end"});
    }
    for(let i=0;i<=4;i++){
      const t=timeMax*i/4;
      text(x(t),plotBottom+20,fmt(t,1),{"text-anchor":i===4?"end":"middle"});
    }
    text((left+width-right)/2,height-1,"补料阶段时间（h）",{"text-anchor":"middle","font-size":compact?11:13});
    svg.append(node("path",{d:`M${left} ${top}V${plotBottom}H${width-right}`,fill:"none",stroke:"#151515"}));
    [cols[1],cols[2]].forEach((column,j)=>{
      const points=rows.filter(r=>Number.isFinite(r[column])).map(r=>`${x(r[1])},${y(r[column])}`).join(" ");
      svg.append(node("polyline",{points,fill:"none",stroke:j?"#666":"#101010","stroke-width":j?2.1:2.5,"stroke-dasharray":j?"8 5":"none"}));
    });
    rows.filter(r=>Number.isFinite(r[cols[0]])).forEach(r=>{
      const dot=node("circle",{cx:x(r[1]),cy:y(r[cols[0]]),r:3.7,fill:"#111",stroke:"#fff","stroke-width":1});
      dot.append(node("title",{},`${fmt(r[1])} h · 实测 ${fmt(r[cols[0]])} g/L`));
      svg.append(dot);
    });
    return svg;
  }
  const renderHero = () => {
    const batch=$("hero-batch").value;
    const rows=pointSeries(batch);
    if(!rows.length) return;
    const width=Math.max(300,Math.round($("hero-curves").clientWidth));
    $("hero-curves").replaceChildren(chart(rows,"dcw","干细胞重",width),chart(rows,"meoh","残余甲醇",width));
    const errs=data.ridgeBatch.rows.filter(r=>r[0]===batch && r[1]==="all");
    const details=errs.map(r=>`${r[2]==="dcw"?"干细胞重":"残余甲醇"} ${fmt(r[4],2)} → ${fmt(r[5],2)} g/L`);
    const analysis=errs.map(r=>{
      const change=r[5]-r[4];
      return (r[2]==="dcw"?"干细胞重":"残余甲醇")+"的平均绝对误差"+(change<0?"降低":"增加")+fmt(Math.abs(change),2)+" 克/升";
    });
    $("hero-caption").textContent=batch+" · "+rows.length+" 个采样时点。实线表示质量平衡预测，虚线表示岭回归校正，黑点表示实测。校正前后平均绝对误差（MAE）依次为："+details.join("；")+"。结果分析："+analysis.join("，")+"。"+(batch==="F5"?"后段两条甲醇预测线都低于实测值。":"");
  };
  $("hero-batch").addEventListener("change",renderHero);
  window.addEventListener("resize",renderHero);
  $("hero-csv").addEventListener("click",()=>csv(`UAB-${$("hero-batch").value}-predictions.csv`,data.predictions.headers,pointSeries($("hero-batch").value)));
  $("hero-svg").addEventListener("click",()=>{
    const ns="http://www.w3.org/2000/svg", svg=document.createElementNS(ns,"svg");
    const batch=$("hero-batch").value;
    svg.setAttribute("viewBox","0 0 640 480");
    svg.setAttribute("width","640");
    svg.setAttribute("height","480");
    svg.setAttribute("font-family","Arial, Noto Sans CJK SC, Microsoft YaHei, sans-serif");
    const label=document.createElementNS(ns,"text");
    label.setAttribute("x","20");label.setAttribute("y","25");label.setAttribute("font-size","18");
    label.textContent=`UAB ${batch} · 整批留出历史回放`;
    svg.append(label);
    const key=document.createElementNS(ns,"text");
    key.setAttribute("x","20");key.setAttribute("y","46");key.setAttribute("font-size","13");
    key.textContent="黑点：实测　实线：质量平衡　虚线：加岭回归";
    svg.append(key);
    const rows=pointSeries(batch);
    [chart(rows,"dcw","干细胞重"),chart(rows,"meoh","残余甲醇")].forEach((copy,i)=>{
      copy.setAttribute("x","10");copy.setAttribute("y",String(54+i*208));
      copy.setAttribute("width","620");copy.setAttribute("height","206");
      svg.append(copy);
    });
    const text=new XMLSerializer().serializeToString(svg);
    const url=URL.createObjectURL(new Blob([text],{type:"image/svg+xml;charset=utf-8"}));
    const a=make("a");a.href=url;a.download=`UAB-${batch}-held-out-curves.svg`;a.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  renderHero();

  const resultDefinitions = {
    metrics:{title:"预测评分 · 全部模型",dataset:data.metrics,group:1,detail:4,notes:"同一任务可以有多个提前量、化验延迟和模型。平均绝对误差（MAE）按任务原单位报告。"},
    batch:{title:"逐批评分 · 原基准模型",path:"result-data/batch.json",group:1,detail:4,notes:"每行对应一个任务、评估设定、留出组和模型。组内有效目标数可在表中核对。"},
    curves:{title:"训练与留出曲线 · 原基准",path:"result-data/curves.json",group:1,detail:5,notes:"保留训练与留出误差的逐步数值，表中曲线类型区分迭代与训练组数。"},
    addedMetrics:{title:"新增变量 · 全部模型评分",path:"result-data/addedMetrics.json",group:0,detail:3,notes:"包含新增变量任务下可评分设置的模型平均绝对误差（MAE）。"},
    addedCurves:{title:"训练与留出曲线 · 新增变量",path:"result-data/addedCurves.json",group:0,detail:4,notes:"用于查阅和重绘新增变量的训练与留出曲线。"},
    settings:{title:"评估设置 · 含不可评分",dataset:data.settings,group:1,detail:6,notes:"历史点不足的设置也可查到。可评分表示该设置拥有可用于历史回放的目标点。"},
    added:{title:"新增变量 · 任务汇总",dataset:data.added,group:1,detail:6,notes:"同一研究可以贡献多个变量任务。模型 MAE 的单位见该行。"},
    ridgeBatch:{title:"岭回归 · 逐批误差",dataset:data.ridgeBatch,group:0,detail:1,notes:"同一批的全段与甲醇上升段分开评分。"},
    predictions:{title:"岭回归 · 原始逐点预测",dataset:data.predictions,group:0,detail:3,notes:"同一时刻并列实测、质量平衡与岭校正，测量单位为 g/L。"},
    perturbation:{title:"输入扰动 · 全部模型记录",path:"result-data/perturbation.json",group:1,detail:2,notes:"扰动种子重复使用原有五个批次。模型记录数反映计算规模。"},
    ridgeGrid:{title:"岭强度 · 全部配置评分",path:"ridge-validation/overnight_summary.csv",group:2,detail:3,notes:"每组岭强度搜索配置对应多行分段或变量评分。已发表的测试设置沿用原表。"}
  };
  const counts=[
    ["原基准可评分设置",data.settings.rows.filter(r=>Number(r[4])>0).length],
    ["原基准模型评分",data.metrics.rows.length],
    ["新增变量任务",data.added.rows.length],
    ["输入扰动模型记录",data.perturbationCount],
    ["岭强度配置",data.ridgeConfigurationCount],
    ["完整曲线图册页数",191]
  ];
  for(const [label,n] of counts){
    const box=make("div");
    box.append(make("strong",fmt(n,0)),make("span",label));
    $("coverage-counts").append(box);
  }

  function parseCsv(text){
    const out=[];
    let record=[], cell="", quoted=false;
    for(let i=0;i<text.length;i++){
      const c=text[i];
      if(c==='"'){
        if(quoted && text[i+1]==='"'){cell+='"';i++;}
        else quoted=!quoted;
      }else if(!quoted && c===","){record.push(cell);cell="";}
      else if(!quoted && c==="\n"){
        record.push(cell.replace(/\r$/,""));
        out.push(record);
        record=[];cell="";
      }else cell+=c;
    }
    if(record.length||cell) out.push([...record,cell]);
    const headers=out.shift();
    if(!headers?.includes("ridge_mae")) throw new Error("Unexpected result file");
    return {headers,rows:out.filter(r=>r.length===headers.length)};
  }

  const view=$("result-view"), group=$("result-group"), detail=$("result-detail"), search=$("result-search");
  const perPage=25;
  let page=1, matches=[], active=null, loadRevision=0;
  const options=(select,choices) => {
    select.replaceChildren(...choices.map(([value,label])=>new Option(label,value)));
  };
  options(view,Object.entries(resultDefinitions).map(([key,d])=>[key,d.title]));
  const unique=(rows,i)=>[...new Set(rows.map(r=>String(r[i]??"")).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"zh-CN",{numeric:true}));
  const filterSelect=(select,rows,col) => options(select,[["","全部"],...unique(rows,col).map(v=>[v,v])]);
  function display(){
    const content=$("result-content");
    const pages=Math.max(1,Math.ceil(matches.length/perPage));
    page=Math.min(page,pages);
    const t=make("table"), head=make("thead"), hr=make("tr"), body=make("tbody");
    for(const title of active.dataset.headers){
      const th=make("th",title);th.scope="col";hr.append(th);
    }
    head.append(hr);
    const offset=(page-1)*perPage;
    for(const r of matches.slice(offset,offset+perPage)){
      const tr=make("tr");for(const cell of r)tr.append(make("td",fmt(cell,6)));body.append(tr);
    }
    t.append(head,body);
    content.replaceChildren(t);
    if(!matches.length)content.append(make("p","未找到符合当前筛选条件的结果。"));
    $("result-count").textContent=`匹配 ${fmt(matches.length,0)} 条 · 共 ${fmt(active.dataset.rows.length,0)} 条`;
    $("result-page").textContent=`第 ${page} / ${fmt(pages,0)} 页`;
    $("result-prev").disabled=page<=1;
    $("result-next").disabled=page>=pages;
    $("result-csv").disabled=!matches.length;
  }
  function filter(){
    if(!active?.dataset) return;
    const needle=search.value.trim().toLowerCase(), first=group.value, second=detail.value;
    matches=active.dataset.rows.filter(r=>{
      if(first && String(r[active.group])!==first) return false;
      if(second && String(r[active.detail])!==second) return false;
      return !needle || r.some(v=>String(v??"").toLowerCase().includes(needle));
    });
    page=1;
    display();
  }
  async function load(){
    const next=resultDefinitions[view.value];
    const revision=++loadRevision;
    active=null;
    $("result-notes").textContent=next.notes;
    for(const id of ["result-prev","result-next","result-csv","result-group","result-detail","result-search"]) $(id).disabled=true;
    if(!next.dataset){
      $("result-count").textContent="正在读取完整评分文件…";
      $("result-content").replaceChildren();
      $("result-page").textContent="";
      try{
        let res=await fetch(next.path).catch(()=>null);
        if(!res?.ok && next.path.endsWith(".csv")) res=await fetch(new URL(next.path,data.live));
        if(!res.ok) throw new Error(String(res.status));
        next.dataset=next.path.endsWith(".csv") ? parseCsv(await res.text()) : await res.json();
      }catch{
        if(revision!==loadRevision) return;
        $("result-count").textContent="当前预览无法读取完整文件。";
        const isCsv=next.path.endsWith(".csv");
        const link=make("a",isCsv?"打开原始岭强度评分 CSV":"打开完整训练结果 ZIP");
        link.href=isCsv ? new URL(next.path,data.live) : new URL(next.title.includes("新增")?"downloads/Additional_Data_Results_Sources.zip":"Fermentation_Public_Training.zip",data.live);
        $("result-content").replaceChildren(link);
        return;
      }
    }
    if(revision!==loadRevision) return;
    active=next;
    filterSelect(group,next.dataset.rows,next.group);
    filterSelect(detail,next.dataset.rows,next.detail);
    [group,detail,search].forEach(el=>el.disabled=false);
    search.value="";
    filter();
  }
  view.addEventListener("change",load);
  group.addEventListener("change",filter);
  detail.addEventListener("change",filter);
  search.addEventListener("input",filter);
  $("result-prev").addEventListener("click",()=>{page--;display();});
  $("result-next").addEventListener("click",()=>{page++;display();});
  $("result-csv").addEventListener("click",()=>csv(`Fermentation-${view.value}.csv`,active.dataset.headers,matches));
  const requested=new URLSearchParams(location.search).get("view");
  if(requested && resultDefinitions[requested]) view.value=requested;
  load();

  $("atlas-page").addEventListener("input",event=>{
    const i=event.currentTarget.valueAsNumber;
    const a=$("atlas-jump");
    const field=event.currentTarget;
    if(!Number.isInteger(i)||!field.validity.valid){
      a.removeAttribute("href");
      a.setAttribute("aria-disabled","true");
      field.setAttribute("aria-invalid","true");
      a.textContent="请输入 1 至 191 的整数页码";
      return;
    }
    a.removeAttribute("aria-disabled");
    field.removeAttribute("aria-invalid");
    a.href=`Fermentation_Complete_Curve_Atlas_BW.pdf#page=${i}`;
    a.textContent=`打开第 ${i} 页`;
  });
})();
