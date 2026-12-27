// Shared measuring code. Everything shown on the site is measured live in the visitor's browser.
const RIVALS = {
  "Roshnai": ["Noto Nastaliq Urdu", "Gulzar", "Vazirmatn"],
  "Roshnai Kitabat": ["Gulzar", "Noto Nastaliq Urdu", "Roshnai"],
  "Roshnai Surkhi": ["Lalezar", "Cairo", "Roshnai Jadeed"],
  "Roshnai Jadeed": ["Alexandria", "Vazirmatn", "Cairo"],
};
const FONTS = [...new Set(Object.entries(RIVALS).flat(2))];
const LABELS = ["رقم بھیجیں", "لاگ اِن کریں", "منسوخ کریں", "محفوظ کریں", "موبائل نمبر", "پاس ورڈ", "ترتیبات", "تلاش کریں", "گھر", "اطلاعات",
  "بل ادا کریں", "کارڈ بلاک کریں", "نیا اکاؤنٹ", "ٹوکری میں ڈالیں", "ڈیلیوری", "ادائیگی کریں", "تصدیق کریں", "پیچھے جائیں", "مدد چاہیے؟", "شیئر کریں",
  "پروفائل", "زبان تبدیل کریں", "خریداری", "السلام علیکم"];
const ctx = document.createElement("canvas").getContext("2d");
const ready = (name, w = 400) => document.fonts.load(`${w} 20px "${name}"`, "ہے کا ۱").then(f => f.length > 0, () => false);

/** Where the ink of `text` lands inside a box `box` px high that centres its line. */
function place(font, text, size, box, weight = 400) {
  ctx.font = `${weight} ${size * 10}px "${font}"`;            // ten times larger, for precision
  const m = ctx.measureText(text), k = 1 / 10;
  const base = box / 2 + (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2 * k;
  const top = base - m.actualBoundingBoxAscent * k, bottom = base + m.actualBoundingBoxDescent * k;
  return { top, bottom, clipped: top < -0.25 || bottom > box + 0.25, off: (top + bottom) / 2 - box / 2, room: Math.min(top, box - bottom) };
}
/** Clipping and centring over all the labels. */
function survey(font, size, box, weight = 400) {
  const r = LABELS.map(t => place(font, t, size, box, weight));
  const offs = r.map(q => Math.abs(q.off)).sort((a, b) => a - b);
  return { clipped: r.filter(q => q.clipped).length, off: offs[offs.length >> 1], total: r.length };
}
function lineHeight(font) {
  ctx.font = `100px "${font}"`;
  const m = ctx.measureText("ا");
  return (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent) / 100;
}
/** Height of a lone alef: how large a font's letters really are at a given size. */
function letterSize(font) {
  ctx.font = `100px "${font}"`;
  const m = ctx.measureText("ا");
  return (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent) / 100;
}
const evenDigits = font => {
  ctx.font = `100px "${font}"`;
  const w = [..."۰۱۲۳۴۵۶۷۸۹"].map(d => ctx.measureText(d).width);
  return Math.max(...w) - Math.min(...w) < 0.5;
};
