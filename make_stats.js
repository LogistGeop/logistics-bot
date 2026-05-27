const pptxgen = require("pptxgenjs");
const fs = require("fs");

// ── Читаем данные ─────────────────────────────────────────────
const state = JSON.parse(fs.readFileSync("game_state.json", "utf8"));
const waybills = (state.waybills || []).filter(w => w.status === "доставлен");

// ── Стоимость товаров в монетах за единицу ────────────────────
const GOODS_PRICE = {
  "Атом": 5, "Оружие": 4, "Авиа": 4, "Самолёты (груз)": 4,
  "Хайтек": 3, "Фарма": 3, "Авто": 3, "Робототехника": 3, "Литий": 3,
  "Войска": 4, "Танки": 4, "Станки": 2, "Металл": 2,
  "Углеводороды": 2, "Пища": 1, "Текстиль": 1, "Другое": 1,
};

// ── Регионы ───────────────────────────────────────────────────
const REGIONS = {
  "Россия": ["Владивосток","Усть-Луга","Новороссийск"],
  "Китай":  ["Шанхай","Тайвань","Пекин"],
  "США":    ["Калифорния","Техас","Вашингтон"],
  "Европа": ["Великобритания","Франция","Германия","Польша","Греталия","Скандинавия"],
};

function getRegion(hub) {
  for (const [region, hubs] of Object.entries(REGIONS)) {
    if (hubs.some(h => hub && hub.toLowerCase().includes(h.toLowerCase()))) return region;
  }
  return "Восток";
}

function price(goods, amount) {
  return (GOODS_PRICE[goods] || 1) * (amount || 0);
}

// ── Считаем статистику ────────────────────────────────────────
let totalUnits = 0, totalCoins = 0;
const exportRegion = {}, importRegion = {};
const exportRegionCoins = {}, importRegionCoins = {};
const countryExportGoods = {}, countryImportGoods = {};
const playerExport = {}, playerExportCoins = {};

const regions = ["Россия", "Китай", "США", "Европа", "Восток"];
regions.forEach(r => {
  exportRegion[r] = 0; importRegion[r] = 0;
  exportRegionCoins[r] = 0; importRegionCoins[r] = 0;
});

const countries = ["Россия", "США", "Европа", "Китай", "Восток"];
countries.forEach(c => {
  countryExportGoods[c] = {}; countryImportGoods[c] = {};
});

for (const w of waybills) {
  const units = w.goods_amount || 0;
  const coins = price(w.goods, units);
  const fromRegion = getRegion(w.hub_from);
  const toRegion   = getRegion(w.hub_to);

  totalUnits += units;
  totalCoins += coins;

  exportRegion[fromRegion] = (exportRegion[fromRegion] || 0) + units;
  importRegion[toRegion]   = (importRegion[toRegion]   || 0) + units;
  exportRegionCoins[fromRegion] = (exportRegionCoins[fromRegion] || 0) + coins;
  importRegionCoins[toRegion]   = (importRegionCoins[toRegion]   || 0) + coins;

  if (countryExportGoods[fromRegion]) {
    const g = w.goods || "Другое";
    countryExportGoods[fromRegion][g] = (countryExportGoods[fromRegion][g] || 0) + units;
  }
  if (countryImportGoods[toRegion]) {
    const g = w.goods || "Другое";
    countryImportGoods[toRegion][g] = (countryImportGoods[toRegion][g] || 0) + units;
  }

  const pname = w.sender_name || "?";
  playerExport[pname] = (playerExport[pname] || 0) + units;
  playerExportCoins[pname] = (playerExportCoins[pname] || 0) + coins;
}

// ── Функции ───────────────────────────────────────────────────
function topGoods(obj, n=3) {
  return Object.entries(obj)
    .sort((a,b)=>b[1]-a[1])
    .slice(0,n)
    .map(([g,v]) => ({ name: g, val: v }));
}

function pct(val, total) {
  if (!total) return 0;
  return Math.round(val * 100 / total);
}

function pieLabels(regionObj) {
  const total = Object.values(regionObj).reduce((a,b)=>a+b,0);
  return regions.map(r => `${r}: ${pct(regionObj[r]||0, total)} %`);
}

// ── Цвета ─────────────────────────────────────────────────────
const PIE_COLORS = ["1A9BC8","F5A623","E74C3C","2ECC71","9B59B6"];
const BG = "000000";
const WHITE = "FFFFFF";
const GOLD  = "F5A623";

// ── Создаём презентацию ───────────────────────────────────────
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";

// ─── СЛАЙД 1: Обложка ─────────────────────────────────────────
{
  const s = pres.addSlide();
  s.background = { color: BG };
  s.addText("ЛОГИСТИКА", {
    x:0, y:1.5, w:10, h:1.2,
    align:"center", fontSize:72, bold:true, color:WHITE, fontFace:"Arial Black",
    charSpacing:12
  });
  s.addText("С Т А Т И С Т И К А", {
    x:0, y:2.9, w:10, h:0.8,
    align:"center", fontSize:36, color:"AAAAAA", fontFace:"Arial", charSpacing:8
  });
}

// ─── СЛАЙД 2: Итоги ───────────────────────────────────────────
{
  const s = pres.addSlide();
  s.background = { color: BG };

  const items = [
    { label:"ВСЕГО ОТПРАВОК",         val: waybills.length.toString() },
    { label:"ЭКСПОРТ В ЕД. ТОВАРА",   val: totalUnits.toLocaleString("ru") },
    { label:"ЭКСПОРТ В МОНЕТАХ",       val: totalCoins.toLocaleString("ru") },
  ];

  items.forEach((item, i) => {
    const y = 0.7 + i * 1.5;
    s.addText(item.val, {
      x:0.5, y, w:9, h:0.9,
      align:"center", fontSize:64, bold:true, color:GOLD, fontFace:"Arial Black"
    });
    s.addText(item.label, {
      x:0.5, y:y+0.9, w:9, h:0.45,
      align:"center", fontSize:20, color:"AAAAAA", fontFace:"Arial"
    });
  });
}

// ─── Вспомогательная функция: слайд с двумя пирогами ──────────
function addPieSlide(title, leftData, leftTitle, rightData, rightTitle) {
  const s = pres.addSlide();
  s.background = { color: BG };

  s.addText(title, {
    x:0, y:0.15, w:10, h:0.7,
    align:"center", fontSize:36, bold:true, color:WHITE, fontFace:"Arial Black"
  });

  const total = regions.reduce((a,r)=>a+(leftData[r]||0),0);
  const lLabels = regions.map(r=>`${r}`);
  const lValues = regions.map(r=>leftData[r]||0);

  const total2 = regions.reduce((a,r)=>a+(rightData[r]||0),0);
  const rValues = regions.map(r=>rightData[r]||0);

  // Левая диаграмма
  s.addChart(pres.charts.PIE, [{
    name:"Экспорт", labels: lLabels, values: lValues
  }], {
    x:0.2, y:0.9, w:4.5, h:4,
    chartColors: PIE_COLORS,
    showPercent: true,
    showLegend: true, legendPos:"b", legendFontSize:11, legendColor:WHITE,
    dataLabelColor: WHITE, dataLabelFontSize:12, dataLabelFontBold:true,
    chartArea:{ fill:{ color:BG } },
  });

  s.addText(leftTitle, {
    x:0.2, y:4.95, w:4.5, h:0.4,
    align:"center", fontSize:14, color:"AAAAAA", fontFace:"Arial"
  });

  // Правая диаграмма
  s.addChart(pres.charts.PIE, [{
    name:"Импорт", labels: lLabels, values: rValues
  }], {
    x:5.1, y:0.9, w:4.5, h:4,
    chartColors: PIE_COLORS,
    showPercent: true,
    showLegend: true, legendPos:"b", legendFontSize:11, legendColor:WHITE,
    dataLabelColor: WHITE, dataLabelFontSize:12, dataLabelFontBold:true,
    chartArea:{ fill:{ color:BG } },
  });

  s.addText(rightTitle, {
    x:5.1, y:4.95, w:4.5, h:0.4,
    align:"center", fontSize:14, color:"AAAAAA", fontFace:"Arial"
  });
}

// ─── СЛАЙД 3: Мировой экспорт ─────────────────────────────────
addPieSlide("МИРОВОЙ ЭКСПОРТ", exportRegion, "В единицах товара", exportRegionCoins, "В монетах");

// ─── СЛАЙД 4: Мировой импорт ──────────────────────────────────
addPieSlide("МИРОВОЙ ИМПОРТ", importRegion, "В единицах товара", importRegionCoins, "В монетах");

// ─── Слайды по странам ────────────────────────────────────────
function addCountrySlide(country) {
  const s = pres.addSlide();
  s.background = { color: BG };

  s.addText(country.toUpperCase(), {
    x:0, y:0.15, w:10, h:0.8,
    align:"center", fontSize:56, bold:true, color:WHITE, fontFace:"Arial Black"
  });

  const expGoods = topGoods(countryExportGoods[country]||{});
  const impGoods = topGoods(countryImportGoods[country]||{});
  const expTotal = Object.values(countryExportGoods[country]||{}).reduce((a,b)=>a+b,0);
  const impTotal = Object.values(countryImportGoods[country]||{}).reduce((a,b)=>a+b,0);

  // Экспорт заголовок
  s.addText("Экспорт", {
    x:0.5, y:1.1, w:4, h:0.5,
    align:"center", fontSize:22, color:"AAAAAA", fontFace:"Arial"
  });

  // Товары экспорта
  expGoods.forEach((g,i)=>{
    s.addText(`${g.name}: ${pct(g.val, expTotal)}%`, {
      x:0.5, y:1.7+i*0.75, w:4, h:0.6,
      align:"center", fontSize:28, bold:true, color:WHITE, fontFace:"Arial"
    });
  });

  // Импорт заголовок
  s.addText("Импорт", {
    x:5.5, y:1.1, w:4, h:0.5,
    align:"center", fontSize:22, color:"AAAAAA", fontFace:"Arial"
  });

  // Товары импорта
  impGoods.forEach((g,i)=>{
    s.addText(`${g.name}: ${pct(g.val, impTotal)}%`, {
      x:5.5, y:1.7+i*0.75, w:4, h:0.6,
      align:"center", fontSize:28, bold:true, color:WHITE, fontFace:"Arial"
    });
  });

  // Разделитель
  s.addShape(pres.shapes.LINE, {
    x:4.9, y:1.1, w:0, h:3.5,
    line:{ color:"444444", width:1 }
  });
}

["Россия","США","Европа","Китай","Восток"].forEach(addCountrySlide);

// ─── СЛАЙД: Экспорт на душу игроков ──────────────────────────
function addPlayerSlide(title, dataObj, label) {
  const s = pres.addSlide();
  s.background = { color: BG };

  s.addText(title, {
    x:0, y:0.15, w:10, h:0.7,
    align:"center", fontSize:34, bold:true, color:WHITE, fontFace:"Arial Black"
  });

  const players = Object.keys(dataObj);
  const total = Object.values(dataObj).reduce((a,b)=>a+b,0);

  // Группируем игроков по регионам
  const regionPlayers = {};
  for (const [pl, val] of Object.entries(dataObj)) {
    const player = (state.players||{});
    let region = "Восток";
    for (const [uid, p] of Object.entries(player)) {
      if (p.name === pl) { region = getRegion(p.hub); break; }
    }
    if (!regionPlayers[region]) regionPlayers[region] = 0;
    regionPlayers[region] += val;
  }

  // Левый пирог - по игрокам
  const pLabels = players.slice(0,8);
  const pValues = pLabels.map(p=>dataObj[p]||0);
  const colors8 = ["1A9BC8","F5A623","E74C3C","2ECC71","9B59B6","E67E22","1ABC9C","E91E63"];

  s.addChart(pres.charts.PIE, [{
    name:label, labels:pLabels, values:pValues
  }], {
    x:0.2, y:0.9, w:4.5, h:4,
    chartColors: colors8,
    showPercent:true,
    showLegend:true, legendPos:"b", legendFontSize:10, legendColor:WHITE,
    dataLabelColor:WHITE, dataLabelFontSize:11, dataLabelFontBold:true,
    chartArea:{ fill:{ color:BG } },
  });

  s.addText("По игрокам", {
    x:0.2, y:4.95, w:4.5, h:0.4,
    align:"center", fontSize:14, color:"AAAAAA"
  });

  // Правый пирог - по регионам
  const rLabels = Object.keys(regionPlayers);
  const rValues2 = Object.values(regionPlayers);

  s.addChart(pres.charts.PIE, [{
    name:label, labels:rLabels, values:rValues2
  }], {
    x:5.1, y:0.9, w:4.5, h:4,
    chartColors: PIE_COLORS,
    showPercent:true,
    showLegend:true, legendPos:"b", legendFontSize:10, legendColor:WHITE,
    dataLabelColor:WHITE, dataLabelFontSize:11, dataLabelFontBold:true,
    chartArea:{ fill:{ color:BG } },
  });

  s.addText("По регионам", {
    x:5.1, y:4.95, w:4.5, h:0.4,
    align:"center", fontSize:14, color:"AAAAAA"
  });
}

addPlayerSlide("ЭКСПОРТ (на душу игроков)", playerExport, "Экспорт");
addPlayerSlide("ЭКСПОРТ В МОНЕТАХ (на душу игроков)", playerExportCoins, "Монеты");

// ─── Финальный слайд ──────────────────────────────────────────
{
  const s = pres.addSlide();
  s.background = { color: BG };
  s.addText("ЛОГИСТИКА", {
    x:0, y:2.0, w:10, h:1.0,
    align:"center", fontSize:60, bold:true, color:WHITE, fontFace:"Arial Black", charSpacing:12
  });
  s.addText("Следующая игра — ещё больше сделок!", {
    x:0, y:3.2, w:10, h:0.6,
    align:"center", fontSize:22, color:"AAAAAA", fontFace:"Arial"
  });
}

// ─── Сохраняем ────────────────────────────────────────────────
pres.writeFile({ fileName: "Статистика_Логистика.pptx" })
  .then(() => console.log("✅ Готово! Файл: Статистика_Логистика.pptx"))
  .catch(e => console.error("Ошибка:", e));
