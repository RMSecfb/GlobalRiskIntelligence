const pages = [
  ["overview", "全球風險總覽"], ["intelligence", "新興風險情報"], ["indicators", "市場監控指標"],
  ["explorer", "跨資產互動分析"], ["topics", "風險主題追蹤"], ["replay", "歷史風險情境回放"],
  ["research", "研究及回測"], ["data", "資料來源及參數管理"],
];
const templates = {
  "美元資金流動性": ["SOFR-IORB", "SOFR-EFFR", "RESERVES", "ONRRP"],
  "股債避險失效": ["SPY", "TLT", "REAL10Y"], "信用與股市背離": ["HY OAS", "SPX"],
  "AI信用風險": ["IG OAS", "SOX"], "科技股壓力": ["QQQ", "VXN", "VXN-VIX"],
  "美國公債壓力": ["UST10Y", "UST30Y", "MOVE"], "日圓套利交易": ["USDJPY", "VIX"],
  "私募信貸": ["BDC_Price_NAV", "HY OAS"], "主權債務": ["UST30Y", "10Y2Y"],
  "系統性金融壓力": ["NFCI", "ANFCI", "STLFSI4"], "亞洲科技股": ["SOX", "USDTWD"],
  "通膨與折現率": ["BE10Y", "REAL10Y", "UST10Y"],
};
const content = document.querySelector("#content");
const nav = document.querySelector("#navigation");
let data = {series:{}, indicators:[], topics:[], evidence:[]};
const palette = ["#006b72","#a44724","#4861a7","#6d5423","#762b78"];

function node(tag, text, parent = content) {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  parent.append(element);
  return element;
}
function table(rows, columns) {
  const target = node("div");
  if (!rows.length) return node("p", "目前沒有可顯示的資料。");
  if (!window.Tabulator) {
    const grid = node("table", null, target);
    const heading = node("tr", null, grid);
    columns.forEach(([title]) => node("th", title, heading));
    rows.forEach(row => {
      const line = node("tr", null, grid);
      columns.forEach(([, field]) => node("td", row[field], line));
    });
    return;
  }
  new window.Tabulator(target, {data:rows, layout:"fitColumns", responsiveLayout:"collapse",
    columns: columns.map(([title, field]) => ({title, field, formatter:"plaintext"}))});
}
function input(parent, label, tag, options) {
  const field = node("label", label, parent);
  const control = node(tag, null, field);
  if (options) options.forEach(value => { node("option", value, control).value = value; });
  return control;
}
function transform(values, mode, kind, unit) {
  const prices = ["Base 100","累積報酬率"].includes(mode);
  if (prices && (kind !== "price" || values.some(x => x <= 0))) return null;
  if (mode === "基點變動" && !["%","bp"].includes(unit)) return null;
  return values.map((x, i) => {
    if (mode === "Base 100") return 100*x/values[0];
    if (mode === "累積報酬率") return 100*(x/values[0]-1);
    if (mode === "基點變動") return (unit === "%" ? 100 : 1)*(x-values[0]);
    if (mode === "歷史百分位" || mode === "Z-score") {
      const previous = values.slice(Math.max(0,i-252),i);
      if (previous.length < 20) return null;
      if (mode === "歷史百分位") return 100*previous.filter(y=>y<=x).length/previous.length;
      const mean = previous.reduce((a,b)=>a+b,0)/previous.length;
      const sd = Math.sqrt(previous.reduce((a,b)=>a+(b-mean)**2,0)/(previous.length-1));
      return sd ? (x-mean)/sd : null;
    }
    return x;
  });
}
function explorer() {
  const settings = JSON.parse(localStorage.getItem("gri-templates") || "{}");
  const controls = node("fieldset");
  controls.className = "controls";
  const selected = input(controls,"市場指標","select",Object.keys(data.series).sort());
  selected.multiple = true;
  const preset = input(controls,"圖表模板","select",["", ...Object.keys(templates), ...Object.keys(settings)]);
  const start = input(controls,"起日","input"); start.type="date";
  const end = input(controls,"迄日","input"); end.type="date";
  const mode = input(controls,"轉換","select",["原始數值","Base 100","累積報酬率","Z-score","歷史百分位","基點變動"]);
  const ma = input(controls,"移動平均","select",["0","5","20","60","120"]);
  const axis = input(controls,"右側 Y 軸指標","select",["",...Object.keys(data.series)]);
  const events = input(controls,"官方研究發布日","input"); events.type="checkbox";
  const reverse = input(controls,"反向右軸","input"); reverse.type="checkbox";
  const message = node("p");
  const chart = node("div"); chart.id="chart";
  let exportRows = [];
  function render() {
    if (!window.Plotly) { message.textContent="Plotly 載入失敗。"; return; }
    const traces = [];
    const skipped = [];
    exportRows = [];
    [...selected.selectedOptions].forEach(({value:key}, i) => {
      const rows = data.series[key].filter(([x])=>(!start.value||x>=start.value)&&(!end.value||x<=end.value));
      const meta = data.indicators.find(item=>item.id===key);
      const x = rows.map(row=>row[0]);
      const y = transform(rows.map(row=>row[1]),mode.value,meta?.kind,meta?.unit);
      if (!y || !rows.length) { skipped.push(key); return; }
      const trace = {x,y,name:key,type:"scatter",mode:"lines",yaxis:key===axis.value?"y2":"y",line:{color:palette[i%palette.length]}};
      traces.push(trace);
      x.forEach((day,j)=>exportRows.push({indicator:key,date:day,value:y[j],transform:mode.value}));
      const n=Number(ma.value);
      if (n) traces.push({...trace,name:key+" MA"+n,line:{...trace.line,dash:"dot"},
        y:y.map((_,j)=>{const w=y.slice(Math.max(0,j-n+1),j+1);return w.length===n&&w.every(Number.isFinite)?w.reduce((a,b)=>a+b,0)/n:null;})});
    });
    message.textContent = skipped.length ? "不適用或區間無資料："+skipped.join("、") :
      traces.length ? "如指標單位不同，可將其中一項移到右側 Y 軸。" : "請選擇已發布的市場指標。";
    const eventDates = new Map();
    if (events.checked && traces.length) {
      const range = traces.flatMap(trace=>[trace.x.at(0),trace.x.at(-1)]).sort();
      for (const [, , , , title, published] of data.evidence) {
        const day = published.slice(0,10);
        if (day >= range[0] && day <= range.at(-1)) eventDates.set(day,title);
      }
    }
    const shapes = Array.from(eventDates.keys(), x=>({type:"line",xref:"x",yref:"paper",x0:x,x1:x,
      y0:0,y1:1,line:{color:"#48717d",dash:"dot",width:1}}));
    if (eventDates.size) message.textContent += " "+Array.from(eventDates,([day,title])=>day+" "+title).join("；");
    window.Plotly.react(chart,traces,{shapes,hovermode:"x unified",margin:{t:30,b:55,l:70,r:70},
      legend:{orientation:"h"}, xaxis:{type:"date",showspikes:true,spikemode:"across"},
      yaxis2:{overlaying:"y",side:"right",autorange:reverse.checked?"reversed":true}}, {responsive:true});
  }
  preset.onchange = () => {
    const saved = settings[preset.value];
    const targets = saved?.keys || templates[preset.value] || [];
    for (const option of selected.options) option.selected = targets.includes(option.value);
    if (saved) {
      start.value=saved.start; end.value=saved.end; mode.value=saved.mode;
      ma.value=saved.ma; axis.value=saved.axis; reverse.checked=saved.reverse; events.checked=Boolean(saved.events);
    }
    render();
    const missing = targets.filter(id=>!data.series[id]);
    if (missing.length) message.textContent += " 此模板未發布："+missing.join("、");
  };
  controls.addEventListener("change", event=>{if(event.target!==preset) render();});
  const name = input(controls,"自訂模板名稱","input");
  node("button","儲存模板",controls).onclick = () => {
    const key = "自訂 · "+name.value.trim();
    if (!name.value.trim()) return;
    if (!Object.hasOwn(settings,key)) node("option",key,preset).value=key;
    settings[key]={keys:[...selected.selectedOptions].map(option=>option.value),start:start.value,end:end.value,
      mode:mode.value,ma:ma.value,axis:axis.value,reverse:reverse.checked,events:events.checked};
    localStorage.setItem("gri-templates",JSON.stringify(settings));
    preset.value=key;
    message.textContent="已儲存 "+key;
  };
  for (const format of ["CSV","Excel"]) node("button",format,controls).onclick = () => {
    if (!window.XLSX || !exportRows.length) return;
    const book=window.XLSX.utils.book_new();
    window.XLSX.utils.book_append_sheet(book,window.XLSX.utils.json_to_sheet(exportRows),"Indicators");
    window.XLSX.writeFile(book,"risk-indicators."+(format==="CSV"?"csv":"xlsx"));
  };
  node("button","PNG",controls).onclick=()=>window.Plotly?.downloadImage(chart,{format:"png",filename:"risk-comparison"});
  render();
}
function renderPage() {
  const [key,title] = pages.find(([id])=>location.hash==="#"+id) || pages[0];
  nav.replaceChildren(); content.replaceChildren();
  for (const [id,label] of pages) {
    const link = node("a",label,nav); link.href="#"+id;
    if (id===key) link.setAttribute("aria-current","page");
  }
  node("h2",title);
  if (key==="explorer") return explorer();
  if (key==="overview") {
    const last=data.last_success ? new Date(data.last_success).toLocaleString("zh-TW",{timeZone:"Asia/Taipei"}) : "尚無";
    node("p","最後完整成功更新（台北時間）："+last);
    node("p","最近更新狀態："+(data.update?.[1] || "尚無資料"));
    node("p","已發布時間序列："+Object.keys(data.series).length+" 項");
    node("h3","異常市場指標");
    node("p","以個別指標先前最多 252 筆觀察值比較。樣本至少 60 筆，且同時達到 |Z| ≥ 2 與百分位尾端 5%。");
    table(data.signals || [],[["指標","indicator"],["觀察日期","observed"],["Z-score","zscore"],
      ["歷史百分位 (%)","percentile"],["基準樣本","sample"]]);
  }
  if (["data","indicators"].includes(key)) {
    table(data.indicators.map(r=>({...r,published:r.published?"已發布":r.latest?"僅本機":"未取得"})),
      [["指標","id"],["單位","unit"],["來源方式","access"],["最新日期","latest"],["狀態","published"],["資料品質","quality"],["來源","source"]]);
  }
  if (key==="topics") table(data.topics.map(([id,name,status])=>({id,name,status})),[["主題","name"],["狀態","status"]]);
  if (key==="intelligence") {
    if (!data.evidence.length) node("p","尚無已收錄的來源證據。");
    data.evidence.forEach(([topic,kind,summary,url,title,published])=>{
      const item=node("article");
      node("h3",title,item); node("p",published.slice(0,10)+" · "+kind+" · "+topic,item);
      node("p",summary,item);
      if (url.startsWith("https://")) node("a","原始來源",item).href=url;
    });
  }
  if (key==="replay") node("p","回放需使用可核實發布時間的資料版本，目前尚未發布回放結果。");
  if (key==="research") node("p","目前尚未發布研究結果。");
}
window.addEventListener("hashchange",renderPage);
renderPage();
try {
  const response = await fetch("./data/snapshot.json");
  if (response.ok) { data=await response.json(); renderPage(); }
} catch (error) {
  console.warn("Snapshot unavailable",error);
}
