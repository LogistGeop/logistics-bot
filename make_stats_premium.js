const pptxgen = require("pptxgenjs");
const fs = require("fs");

// ══════════════════════════════════════════════════════════════
//  ДИЗАЙН-СИСТЕМА
// ══════════════════════════════════════════════════════════════
const C = {
  bg:        "080F1F",   // глубокий тёмно-синий фон
  card:      "0D1B35",   // карточки чуть светлее
  card2:     "112240",   // второй вариант карточки
  gold:      "D4A843",   // золотой акцент
  gold2:     "F0C060",   // светлое золото
  blue:      "1A6EBF",   // синий акцент
  blueLight: "4FC3F7",   // светло-голубой
  white:     "FFFFFF",
  muted:     "7B8FA6",
  divider:   "1A3058",
};

const PIE_COLORS_MAIN  = ["1A6EBF","D4A843","2ECC71","E74C3C","9B59B6"];
const PIE_COLORS_ALT   = ["D4A843","1A6EBF","E67E22","27AE60","8E44AD"];

const GOODS_PRICE = {
  "Атом":5,"Оружие":4,"Авиа":4,"Самолёты (груз)":4,
  "Хайтек":3,"Фарма":3,"Авто":3,"Робототехника":3,"Литий":3,
  "Войска":4,"Танки":4,"Станки":2,"Металл":2,
  "Углеводороды":2,"Пища":1,"Текстиль":1,"Другое":1,
};

const REGIONS = {
  "Россия": ["Владивосток","Усть-Луга","Новороссийск"],
  "Китай":  ["Шанхай","Тайвань","Пекин"],
  "США":    ["Калифорния","Техас","Вашингтон"],
  "Европа": ["Великобритания","Франция","Германия","Польша","Греталия","Скандинавия"],
};

const REGION_FLAGS = {
  "Россия":"🇷🇺","Китай":"🇨🇳","США":"🇺🇸","Европа":"🇪🇺","Восток":"🌍"
};

function getRegion(hub) {
  for (const [r,hubs] of Object.entries(REGIONS))
    if (hubs.some(h => hub && hub.toLowerCase().includes(h.toLowerCase()))) return r;
  return "Восток";
}
function price(goods, amount) { return (GOODS_PRICE[goods]||1)*(amount||0); }
function pct(v,t) { return t?Math.round(v*100/t):0; }
function topGoods(obj,n=3) {
  return Object.entries(obj).sort((a,b)=>b[1]-a[1]).slice(0,n).map(([g,v])=>({name:g,val:v}));
}

// ══════════════════════════════════════════════════════════════
//  ЧИТАЕМ ДАННЫЕ
// ══════════════════════════════════════════════════════════════
const state = JSON.parse(fs.readFileSync("game_state.json","utf8"));
const waybills = (state.waybills||[]).filter(w=>w.status==="доставлен");

let totalUnits=0, totalCoins=0, totalWaybills=waybills.length;
const expReg={}, impReg={}, expRegC={}, impRegC={};
const cntExp={}, cntImp={};
const playerExp={}, playerExpC={};
const regions=["Россия","Китай","США","Европа","Восток"];

regions.forEach(r=>{
  expReg[r]=0;impReg[r]=0;expRegC[r]=0;impRegC[r]=0;
  cntExp[r]={};cntImp[r]={};
});

for (const w of waybills) {
  const u=w.goods_amount||0, c=price(w.goods,u);
  const fr=getRegion(w.hub_from), to=getRegion(w.hub_to);
  totalUnits+=u; totalCoins+=c;
  expReg[fr]+=u; impReg[to]+=u;
  expRegC[fr]+=c; impRegC[to]+=c;
  if(cntExp[fr]) { const g=w.goods||"Другое"; cntExp[fr][g]=(cntExp[fr][g]||0)+u; }
  if(cntImp[to]) { const g=w.goods||"Другое"; cntImp[to][g]=(cntImp[to][g]||0)+u; }
  const pn=w.sender_name||"?";
  playerExp[pn]=(playerExp[pn]||0)+u;
  playerExpC[pn]=(playerExpC[pn]||0)+c;
}

// ══════════════════════════════════════════════════════════════
//  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ РИСОВАНИЯ
// ══════════════════════════════════════════════════════════════
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";

// Фоновый прямоугольник (карточка)
function card(s, x,y,w,h, color=C.card) {
  s.addShape(pres.shapes.RECTANGLE, {
    x,y,w,h, fill:{color}, line:{color:C.divider,width:1},
    shadow:{type:"outer",color:"000000",blur:12,offset:3,angle:135,opacity:0.4}
  });
}

// Заголовок слайда
function slideTitle(s, text, sub="") {
  s.addText(text, {
    x:0.4, y:0.18, w:9.2, h:0.65,
    fontSize:34, bold:true, color:C.white, fontFace:"Arial Black",
    charSpacing:2
  });
  if (sub) {
    s.addText(sub, {
      x:0.4, y:0.83, w:9.2, h:0.3,
      fontSize:14, color:C.muted, fontFace:"Arial"
    });
  }
  // Золотая линия под заголовком
  s.addShape(pres.shapes.RECTANGLE, {
    x:0.4, y:0.87, w:1.2, h:0.04, fill:{color:C.gold}, line:{color:C.gold}
  });
}

// Большая цифра-карточка
function statCard(s, x,y,w,h, num, label, color=C.gold) {
  card(s,x,y,w,h);
  s.addText(num, {
    x:x+0.15,y:y+0.18,w:w-0.3,h:h*0.55,
    align:"center", fontSize:48, bold:true, color:color, fontFace:"Arial Black"
  });
  s.addText(label, {
    x:x+0.15,y:y+h*0.65,w:w-0.3,h:h*0.3,
    align:"center", fontSize:13, color:C.muted, fontFace:"Arial"
  });
}

// ══════════════════════════════════════════════════════════════
//  СЛАЙД 1 — ОБЛОЖКА
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = {color:C.bg};

  // Декоративные круги на фоне
  s.addShape(pres.shapes.OVAL,{x:7.5,y:-1,w:5,h:5,fill:{color:C.blue,transparency:88},line:{color:C.blue,transparency:80}});
  s.addShape(pres.shapes.OVAL,{x:8.5,y:0.5,w:3,h:3,fill:{color:C.gold,transparency:90},line:{color:C.gold,transparency:85}});
  s.addShape(pres.shapes.OVAL,{x:-1.5,y:3,w:4,h:4,fill:{color:C.blue,transparency:88},line:{color:C.blue,transparency:80}});

  // Золотая вертикальная полоса слева
  s.addShape(pres.shapes.RECTANGLE,{x:0.45,y:1.4,w:0.06,h:2.8,fill:{color:C.gold},line:{color:C.gold}});

  s.addText("ЛОГИСТИКА", {
    x:0.7,y:1.35,w:8.5,h:1.3,
    fontSize:82,bold:true,color:C.white,fontFace:"Arial Black",charSpacing:6
  });
  s.addText("С Т А Т И С Т И К А", {
    x:0.7,y:2.6,w:8,h:0.7,
    fontSize:32,color:C.gold,fontFace:"Arial",charSpacing:10
  });
  s.addShape(pres.shapes.RECTANGLE,{x:0.7,y:3.4,w:6,h:0.03,fill:{color:C.divider},line:{color:C.divider}});
  s.addText("Итоги игры • Аналитика торговли", {
    x:0.7,y:3.55,w:8,h:0.4,
    fontSize:16,color:C.muted,fontFace:"Arial",italic:true
  });
}

// ══════════════════════════════════════════════════════════════
//  СЛАЙД 2 — ИТОГИ
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = {color:C.bg};
  slideTitle(s,"ИТОГИ ИГРЫ","Ключевые показатели");

  // 3 большие карточки
  const stats = [
    {num:totalWaybills.toString(), label:"ВСЕГО ОТПРАВОК", color:C.gold2},
    {num:totalUnits.toLocaleString("ru"), label:"ЕДИНИЦ ТОВАРА", color:C.blueLight},
    {num:totalCoins.toLocaleString("ru"), label:"МОНЕТ", color:C.gold},
  ];
  stats.forEach((st,i)=>{
    statCard(s, 0.3+i*3.22, 1.2, 2.95, 2.2, st.num, st.label, st.color);
  });

  // Строка с топ регионом-экспортёром
  const topExp = Object.entries(expReg).sort((a,b)=>b[1]-a[1])[0];
  const topImp = Object.entries(impReg).sort((a,b)=>b[1]-a[1])[0];

  card(s, 0.3, 3.65, 4.4, 1.2);
  s.addText("🏆 Топ экспортёр", {x:0.5,y:3.72,w:4,h:0.35,fontSize:13,color:C.muted});
  s.addText(`${topExp[0]}  —  ${topExp[1]} ед.`, {x:0.5,y:4.05,w:4,h:0.55,fontSize:22,bold:true,color:C.gold,fontFace:"Arial Black"});

  card(s, 5.3, 3.65, 4.4, 1.2);
  s.addText("📥 Топ импортёр", {x:5.5,y:3.72,w:4,h:0.35,fontSize:13,color:C.muted});
  s.addText(`${topImp[0]}  —  ${topImp[1]} ед.`, {x:5.5,y:4.05,w:4,h:0.55,fontSize:22,bold:true,color:C.blueLight,fontFace:"Arial Black"});
}

// ══════════════════════════════════════════════════════════════
//  СЛАЙДЫ 3-4 — МИРОВОЙ ЭКСПОРТ / ИМПОРТ
// ══════════════════════════════════════════════════════════════
function addWorldSlide(title, sub, leftData, rightData) {
  const s = pres.addSlide();
  s.background = {color:C.bg};
  slideTitle(s, title, sub);

  // Левая диаграмма — единицы
  s.addText("В единицах товара", {x:0.3,y:1.1,w:4.4,h:0.35,align:"center",fontSize:14,color:C.muted});
  s.addChart(pres.charts.PIE, [{
    name:"", labels:regions, values:regions.map(r=>leftData[r]||0)
  }], {
    x:0.1, y:1.45, w:4.7, h:3.7,
    chartColors:PIE_COLORS_MAIN,
    showPercent:true,
    showLegend:true, legendPos:"b", legendFontSize:12, legendColor:C.white,
    dataLabelColor:C.white, dataLabelFontSize:12, dataLabelFontBold:true,
    chartArea:{fill:{color:C.bg}},
  });

  // Разделитель
  s.addShape(pres.shapes.RECTANGLE,{x:4.9,y:1.1,w:0.03,h:4.1,fill:{color:C.divider},line:{color:C.divider}});

  // Правая диаграмма — монеты
  s.addText("В монетах", {x:5.1,y:1.1,w:4.7,h:0.35,align:"center",fontSize:14,color:C.muted});
  s.addChart(pres.charts.PIE, [{
    name:"", labels:regions, values:regions.map(r=>rightData[r]||0)
  }], {
    x:5.1, y:1.45, w:4.7, h:3.7,
    chartColors:PIE_COLORS_ALT,
    showPercent:true,
    showLegend:true, legendPos:"b", legendFontSize:12, legendColor:C.white,
    dataLabelColor:C.white, dataLabelFontSize:12, dataLabelFontBold:true,
    chartArea:{fill:{color:C.bg}},
  });
}

addWorldSlide("МИРОВОЙ ЭКСПОРТ","Распределение по регионам", expReg, expRegC);
addWorldSlide("МИРОВОЙ ИМПОРТ","Распределение по регионам", impReg, impRegC);

// ══════════════════════════════════════════════════════════════
//  СЛАЙДЫ ПО СТРАНАМ
// ══════════════════════════════════════════════════════════════
function addCountrySlide(country) {
  const s = pres.addSlide();
  s.background = {color:C.bg};

  const flag = REGION_FLAGS[country]||"🌍";
  const expG = topGoods(cntExp[country]||{},4);
  const impG = topGoods(cntImp[country]||{},4);
  const expT = Object.values(cntExp[country]||{}).reduce((a,b)=>a+b,0);
  const impT = Object.values(cntImp[country]||{}).reduce((a,b)=>a+b,0);

  // Заголовок
  s.addText(`${flag}  ${country.toUpperCase()}`, {
    x:0.4,y:0.12,w:9.2,h:0.8,
    fontSize:42,bold:true,color:C.white,fontFace:"Arial Black"
  });
  s.addShape(pres.shapes.RECTANGLE,{x:0.4,y:0.9,w:0.06,h:3.8,fill:{color:C.gold},line:{color:C.gold}});

  // Экспорт — левая часть
  card(s,0.6,1.0,4.0,0.55,C.card2);
  s.addText("📤  ЭКСПОРТ", {x:0.75,y:1.05,w:3.7,h:0.42,fontSize:16,bold:true,color:C.gold,fontFace:"Arial Black"});

  expG.forEach((g,i)=>{
    const y = 1.7+i*0.85;
    const barW = expT>0 ? 3.4*(g.val/expT) : 0;
    // Бар
    s.addShape(pres.shapes.RECTANGLE,{x:0.65,y:y+0.38,w:3.5,h:0.18,fill:{color:C.divider},line:{color:C.divider}});
    s.addShape(pres.shapes.RECTANGLE,{x:0.65,y:y+0.38,w:Math.max(barW,0.05),h:0.18,fill:{color:C.gold},line:{color:C.gold}});
    s.addText(g.name, {x:0.65,y,w:2.8,h:0.38,fontSize:16,bold:true,color:C.white,fontFace:"Arial"});
    s.addText(`${pct(g.val,expT)}%`, {x:3.5,y,w:0.9,h:0.38,align:"right",fontSize:18,bold:true,color:C.gold2,fontFace:"Arial Black"});
  });

  // Импорт — правая часть
  card(s,5.4,1.0,4.0,0.55,C.card2);
  s.addText("📥  ИМПОРТ", {x:5.55,y:1.05,w:3.7,h:0.42,fontSize:16,bold:true,color:C.blueLight,fontFace:"Arial Black"});

  impG.forEach((g,i)=>{
    const y = 1.7+i*0.85;
    const barW = impT>0 ? 3.4*(g.val/impT) : 0;
    s.addShape(pres.shapes.RECTANGLE,{x:5.45,y:y+0.38,w:3.5,h:0.18,fill:{color:C.divider},line:{color:C.divider}});
    s.addShape(pres.shapes.RECTANGLE,{x:5.45,y:y+0.38,w:Math.max(barW,0.05),h:0.18,fill:{color:C.blueLight},line:{color:C.blueLight}});
    s.addText(g.name, {x:5.45,y,w:2.8,h:0.38,fontSize:16,bold:true,color:C.white,fontFace:"Arial"});
    s.addText(`${pct(g.val,impT)}%`, {x:8.35,y,w:0.9,h:0.38,align:"right",fontSize:18,bold:true,color:C.blueLight,fontFace:"Arial Black"});
  });

  // Итоги внизу
  card(s,0.6,5.0,4.0,0.5);
  s.addText(`Всего экспорт: ${expT.toLocaleString("ru")} ед.`, {x:0.75,y:5.05,w:3.7,h:0.4,fontSize:14,color:C.muted});
  card(s,5.4,5.0,4.0,0.5);
  s.addText(`Всего импорт: ${impT.toLocaleString("ru")} ед.`, {x:5.55,y:5.05,w:3.7,h:0.4,fontSize:14,color:C.muted});
}

["Россия","США","Европа","Китай","Восток"].forEach(addCountrySlide);

// ══════════════════════════════════════════════════════════════
//  РЕЙТИНГ ИГРОКОВ
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = {color:C.bg};
  slideTitle(s,"РЕЙТИНГ ИГРОКОВ","По объёму экспорта");

  const sorted = Object.entries(playerExp).sort((a,b)=>b[1]-a[1]);
  const maxVal = sorted[0]?.[1]||1;
  const medals = ["🥇","🥈","🥉"];

  sorted.slice(0,7).forEach(([name,val],i)=>{
    const y = 1.15+i*0.62;
    const barW = 7.0*(val/maxVal);
    const isTop = i<3;

    // Фон строки
    if (isTop) {
      s.addShape(pres.shapes.RECTANGLE,{x:0.3,y:y-0.02,w:9.4,h:0.56,
        fill:{color:C.card2},line:{color:isTop?C.gold:C.divider,width:isTop?1:0.5}});
    }

    // Медаль / номер
    s.addText(medals[i]||(i+1).toString(), {
      x:0.35,y,w:0.55,h:0.45,align:"center",fontSize:20,bold:true,
      color:isTop?C.gold:C.muted,fontFace:"Arial Black"
    });

    // Имя
    s.addText(name, {
      x:1.0,y:y+0.04,w:2.5,h:0.38,fontSize:15,bold:isTop,
      color:isTop?C.white:C.muted,fontFace:"Arial"
    });

    // Бар
    s.addShape(pres.shapes.RECTANGLE,{x:3.6,y:y+0.16,w:7.0,h:0.2,fill:{color:C.divider},line:{color:C.divider}});
    s.addShape(pres.shapes.RECTANGLE,{x:3.6,y:y+0.16,w:Math.max(barW,0.1),h:0.2,
      fill:{color:isTop?C.gold:C.blue},line:{color:isTop?C.gold:C.blue}});

    // Значение
    s.addText(`${val.toLocaleString("ru")} ед.`, {
      x:3.6+barW+0.1,y,w:1.8,h:0.38,fontSize:13,bold:isTop,
      color:isTop?C.gold2:C.muted,fontFace:"Arial"
    });
  });
}

// ══════════════════════════════════════════════════════════════
//  РЕЙТИНГ В МОНЕТАХ
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = {color:C.bg};
  slideTitle(s,"РЕЙТИНГ В МОНЕТАХ","По стоимости экспорта");

  const sorted = Object.entries(playerExpC).sort((a,b)=>b[1]-a[1]);
  const maxVal = sorted[0]?.[1]||1;
  const medals = ["🥇","🥈","🥉"];

  sorted.slice(0,7).forEach(([name,val],i)=>{
    const y = 1.15+i*0.62;
    const barW = 7.0*(val/maxVal);
    const isTop = i<3;

    if (isTop) {
      s.addShape(pres.shapes.RECTANGLE,{x:0.3,y:y-0.02,w:9.4,h:0.56,
        fill:{color:C.card2},line:{color:C.gold,width:1}});
    }

    s.addText(medals[i]||(i+1).toString(), {
      x:0.35,y,w:0.55,h:0.45,align:"center",fontSize:20,bold:true,
      color:isTop?C.gold:C.muted,fontFace:"Arial Black"
    });
    s.addText(name, {
      x:1.0,y:y+0.04,w:2.5,h:0.38,fontSize:15,bold:isTop,
      color:isTop?C.white:C.muted,fontFace:"Arial"
    });

    s.addShape(pres.shapes.RECTANGLE,{x:3.6,y:y+0.16,w:7.0,h:0.2,fill:{color:C.divider},line:{color:C.divider}});
    s.addShape(pres.shapes.RECTANGLE,{x:3.6,y:y+0.16,w:Math.max(barW,0.1),h:0.2,
      fill:{color:isTop?C.gold:"D4A843"},line:{color:isTop?C.gold:C.gold}});

    s.addText(`${val.toLocaleString("ru")} 🪙`, {
      x:3.6+barW+0.1,y,w:2.0,h:0.38,fontSize:13,bold:isTop,
      color:isTop?C.gold2:C.muted,fontFace:"Arial"
    });
  });
}

// ══════════════════════════════════════════════════════════════
//  ФИНАЛЬНЫЙ СЛАЙД
// ══════════════════════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = {color:C.bg};

  s.addShape(pres.shapes.OVAL,{x:6.5,y:-1.5,w:6,h:6,fill:{color:C.blue,transparency:88},line:{color:C.blue,transparency:80}});
  s.addShape(pres.shapes.OVAL,{x:-2,y:2,w:5,h:5,fill:{color:C.gold,transparency:90},line:{color:C.gold,transparency:85}});

  s.addShape(pres.shapes.RECTANGLE,{x:0.45,y:1.8,w:0.06,h:2.0,fill:{color:C.gold},line:{color:C.gold}});

  s.addText("СПАСИБО", {
    x:0.7,y:1.75,w:8.5,h:1.1,
    fontSize:78,bold:true,color:C.white,fontFace:"Arial Black",charSpacing:8
  });
  s.addText("за участие в игре!", {
    x:0.7,y:2.85,w:7,h:0.65,
    fontSize:28,color:C.gold,fontFace:"Arial",italic:true
  });
  s.addShape(pres.shapes.RECTANGLE,{x:0.7,y:3.6,w:5,h:0.03,fill:{color:C.divider},line:{color:C.divider}});
  s.addText("До следующей игры 🚢", {
    x:0.7,y:3.75,w:7,h:0.4,
    fontSize:16,color:C.muted,fontFace:"Arial"
  });
}

// ══════════════════════════════════════════════════════════════
//  СОХРАНЯЕМ
// ══════════════════════════════════════════════════════════════
pres.writeFile({fileName:"Статистика_Логистика.pptx"})
  .then(()=>console.log("✅ Готово! Файл: Статистика_Логистика.pptx"))
  .catch(e=>console.error("Ошибка:",e));
