// Text: "خط نستعلیق", Urdu Wikipedia, revision 12145694, CC BY-SA 4.0. Shortened.
const ARTICLE = `<h4>خط نستعلیق</h4>
<p>نستعلیق (نسخ اور تعلیق کا مرکب) یا خط پارسی فن خطاطی کا ایک اہم، مشہور اور خوب صورت ترین خط ہے جس میں عموماً فارسی-عربی حروف تہجی استعمال کرنے والی زبانیں لکھی جاتی ہیں۔ عصر حاضر میں اس خط کا سب سے زیادہ استعمال اُردو زبان میں ہوتا ہے۔ یہ ایران میں چودھویں اور پندرھویں صدی عیسوی میں پروان چڑھا۔</p>
<p>میرعلی تبریزی کے بارے میں یہ بھی کہا جاتا ہے کہ ایک رات انھوں نے خواب میں ہنسوں کو اڑتے ہوئے دیکھا اور دورانِ پرواز میں ان کے لچکدار جسم اور ان کے پروں کی خوبصورت حرکت سے متاثر ہوکر بیدار ہونے پر نستعلیق خط کو ایجاد کیا۔</p>
<p>مغلیہ سلطنت نے برّصغیر پاک و ہند پر اپنی حکومت کے دوران میں فارسی کو عدالتی زبان کے طور پر استعمال کیا۔ پاکستان میں اُردو کی تقریباً تمام تحاریر و تصانیف اِسی رسم الخط میں لکھی جاتی ہیں۔ اسے لکھنے کے لیے 5 سے 10 ملی میٹر کے قلم اور سیاہی استعمال کی جاتی ہے۔</p>`;
const APP = `<h4>موجودہ بیلنس Rs. 12,450</h4>
${["رقم بھیجیں", "بل ادا کریں", "کارڈ بلاک کریں", "محفوظ کریں"].map(t => `<div style="height:44px;border-radius:10px;background:#14204a;color:#fff;display:flex;align-items:center;justify-content:center;overflow:hidden;margin:10px 0;font-size:16px;font-weight:600">${t}</div>`).join("")}
${[["بجلی کا بل", "Rs. 3,200"], ["JazzCash سے ٹرانسفر", "Rs. 500"]].map(([a, b]) => `<div style="height:48px;border-bottom:1px solid #ccd0d8;display:flex;align-items:center;justify-content:space-between;overflow:hidden;font-size:16px"><span>${a}</span><span>${b}</span></div>`).join("")}
<p style="font-size:16px;margin-top:10px">آپ کا OTP کوڈ 4829 ہے۔ یہ کوڈ کسی کو نہ بتائیں۔</p>`;
// Mirza Ghalib (1797-1869), public domain
const VERSE = `<div class="verse">ہزاروں خواہشیں ایسی کہ ہر خواہش پہ دم نکلے<br>بہت نکلے مرے ارمان لیکن پھر بھی کم نکلے</div><div class="verse">دلِ ناداں تجھے ہوا کیا ہے<br>آخر اس درد کی دوا کیا ہے</div>`;
const PAGES = { article: ARTICLE, app: APP, verse: VERSE };
