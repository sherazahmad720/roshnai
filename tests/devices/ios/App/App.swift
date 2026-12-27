import SwiftUI
import UIKit
import CoreText

let ink = Color(red: 0.08, green: 0.125, blue: 0.29), amber = Color(red: 0.95, green: 0.655, blue: 0.106), paper = Color(red: 0.94, green: 0.917, blue: 0.85)
func r(_ s: CGFloat, _ w: String = "Regular") -> Font { .custom("Roshnai-\(w)", fixedSize: s) }
func k(_ s: CGFloat, _ w: String = "Regular") -> Font { .custom("RoshnaiKitabat-\(w)", fixedSize: s) }
func j(_ s: CGFloat, _ w: String = "Regular") -> Font { .custom("RoshnaiJadeed-\(w)", fixedSize: s) }

struct Bank: View {
  let rows = [("بجلی کا بل", "Rs. 3,200"), ("\u{200F}JazzCash سے ٹرانسفر", "Rs. 500"), ("موبائل لوڈ", "Rs. 1,000"), ("اسکول کی فیس", "Rs. 8,450")]
  var body: some View {
    VStack(alignment: .leading, spacing: 14) {
      HStack { Text("السلام علیکم").font(r(24, "SemiBold")); Spacer(); Text("۲۷ دسمبر").font(r(18)) }
      VStack(alignment: .leading, spacing: 0) {
        Text("موجودہ بیلنس").font(r(18)); Text("Rs. 12,450.75").font(r(36, "SemiBold"))
      }.frame(maxWidth: .infinity, alignment: .leading).padding(20).background(ink).foregroundColor(.white).cornerRadius(20)
      HStack(spacing: 12) {
        Text("رقم بھیجیں").font(r(18, "SemiBold")).frame(maxWidth: .infinity).frame(height: 48).background(amber).cornerRadius(12)
        Text("بل ادا کریں").font(r(18, "SemiBold")).frame(maxWidth: .infinity).frame(height: 48).overlay(RoundedRectangle(cornerRadius: 12).stroke(ink))
      }
      Text("آج کی ادائیگیاں").font(r(21, "SemiBold")).padding(.top, 8)
      VStack(spacing: 0) { ForEach(rows, id: \.0) { a in HStack { Text(a.0).font(r(18)); Spacer(); Text(a.1).font(r(17)) }.frame(height: 56); Divider() } }
      Text("آپ کا OTP کوڈ 4829 ہے۔ یہ کوڈ کسی کو نہ بتائیں، بینک کبھی آپ سے کوڈ نہیں مانگتا۔").font(r(18)).fixedSize(horizontal: false, vertical: true).padding(.top, 4)
      Spacer()
      HStack { ForEach(["گھر", "تلاش", "بچت", "ترتیبات"], id: \.self) { Text($0).font(r(17)).frame(maxWidth: .infinity) } }.frame(height: 56).background(Color.white).cornerRadius(16)
    }.padding(20).foregroundColor(ink).background(Color(red: 0.93, green: 0.945, blue: 0.975))
  }
}
struct News: View {
  var body: some View {
    VStack(spacing: 6) {
      Text("روزنامہ قلم").font(k(66, "Bold")).frame(maxWidth: .infinity)
      Rectangle().frame(height: 3); HStack { Text("جلد ۱ شمارہ ۱"); Spacer(); Text("قیمت پچاس پیسے") }.font(k(16)); Rectangle().frame(height: 1)
      Text("شہر میں کتابوں کا میلہ").font(k(44, "Bold"))
      Text("پہلے ہی دن ہزاروں لوگ پہنچ گئے").font(k(24, "Bold")); Rectangle().frame(height: 1)
      Text("لاہور (نامہ نگار) شہر کے بڑے باغ میں کتابوں کا سالانہ میلہ شروع ہو گیا ہے۔ صبح سے ہی لوگ اپنے بچوں کے ساتھ آنا شروع ہو گئے تھے اور دوپہر تک باغ میں تل دھرنے کی جگہ نہ رہی۔ میلے میں پرانی اور نئی کتابیں کم قیمت پر مل رہی ہیں۔").font(k(22)).frame(maxWidth: .infinity, alignment: .leading)
      Text("موسم کا حال").font(k(30, "Bold"))
      Text("آج دن بھر ہلکی دھوپ رہے گی، شام کو ٹھنڈی ہوا چلے گی۔ پہاڑوں پر برف پڑنے کا امکان ہے۔ کل صبح دھند ہو گی، گاڑی آہستہ چلائیں۔").font(k(22)).frame(maxWidth: .infinity, alignment: .leading)
      Spacer()
    }.padding(20).foregroundColor(Color(red: 0.11, green: 0.098, blue: 0.082)).background(paper)
  }
}
struct Dash: View {
  var body: some View {
    VStack(alignment: .leading, spacing: 16) {
      Text("آج کی فروخت").font(j(22, "Medium")); Text("۸۴٬۲۵۰").font(j(76, "Black")); Text("روپے، کل سے ۱۲٪ زیادہ").font(j(20, "Medium"))
      HStack(alignment: .bottom, spacing: 10) { ForEach([0.45, 0.6, 0.4, 0.75, 0.55, 0.9, 1.0], id: \.self) { h in RoundedRectangle(cornerRadius: 8).fill(ink).frame(height: 170 * h) } }.frame(height: 170)
      ForEach([("نئے گاہک", "۴۶"), ("کھلے آرڈر", "۱۷"), ("واپسی", "۳")], id: \.0) { a in HStack { Text(a.0).font(j(23, "SemiBold")); Spacer(); Text(a.1).font(j(30, "Bold")) }.padding(.horizontal, 18).frame(height: 66).background(Color.white.opacity(0.45)).cornerRadius(16) }
      Text("تمام آرڈر دیکھیں").font(j(20, "Bold")).foregroundColor(amber).frame(maxWidth: .infinity).frame(height: 56).background(ink).cornerRadius(16)
      Spacer()
    }.padding(22).foregroundColor(ink).background(amber)
  }
}
struct Sizes: View {
  let t = "ہم اردو سے محبت کرتے ہیں"
  var body: some View {
    VStack(alignment: .leading, spacing: 10) {
      ForEach([34, 24, 18, 15, 12], id: \.self) { (s: Int) in Text(t).font(r(CGFloat(s))) }; Divider()
      ForEach([34, 24, 18, 15, 12], id: \.self) { (s: Int) in Text(t).font(k(CGFloat(s))) }; Divider()
      ForEach([34, 24, 18, 15, 12], id: \.self) { (s: Int) in Text(t).font(j(CGFloat(s))) }; Spacer()
    }.frame(maxWidth: .infinity, alignment: .leading).padding(22).foregroundColor(.black).background(Color.white)
  }
}
/// Real layout on this device: where does each label's ink land in a 44pt button?
func measure() -> [[String: Any]] {
  let labels = ["رقم بھیجیں", "لاگ اِن کریں", "منسوخ کریں", "محفوظ کریں", "موبائل نمبر", "پاس ورڈ", "ترتیبات", "تلاش کریں", "گھر", "اطلاعات", "بل ادا کریں", "کارڈ بلاک کریں", "نیا اکاؤنٹ", "ٹوکری میں ڈالیں", "ڈیلیوری", "ادائیگی کریں", "تصدیق کریں", "پیچھے جائیں", "مدد چاہیے؟", "شیئر کریں", "پروفائل", "زبان تبدیل کریں", "خریداری", "السلام علیکم"]
  return ["Roshnai-Regular", "Roshnai-Bold", "RoshnaiKitabat-Regular", "RoshnaiKitabat-Bold", "RoshnaiJadeed-Regular", "RoshnaiJadeed-Black"].map { name in
    guard let f = UIFont(name: name, size: 16) else { return ["font": name, "missing": true] }
    var cut = 0, tight = 99.0
    for l in labels {
      let line = CTLineCreateWithAttributedString(NSAttributedString(string: l, attributes: [.font: f])), b = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
      let base = 22 - (f.ascender - f.descender) / 2 + f.ascender, top = base - b.maxY, bottom = 44 - (base - b.minY)
      if min(top, bottom) < 0 { cut += 1 }; tight = min(tight, Double(min(top, bottom)))
    }
    return ["font": name, "labels": labels.count, "cut": cut, "tightest": (tight * 10).rounded() / 10, "lineHeight": Double(f.lineHeight / 16)]
  }
}
struct Root: View {
  @State var page = 0
  let names = ["bank", "news", "dashboard", "sizes"]
  var body: some View {
    ZStack { [AnyView(Bank()), AnyView(News()), AnyView(Dash()), AnyView(Sizes())][page] }
      .environment(\.layoutDirection, .rightToLeft).preferredColorScheme(.light)
      .onTapGesture { page = (page + 1) % 4 }
      .task {
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        for i in 0..<4 {
          page = i; try? await Task.sleep(nanoseconds: 900_000_000)
          guard let w = (UIApplication.shared.connectedScenes.first as? UIWindowScene)?.windows.first else { continue }
          let img = UIGraphicsImageRenderer(bounds: w.bounds).image { _ in w.drawHierarchy(in: w.bounds, afterScreenUpdates: true) }
          try? img.pngData()?.write(to: dir.appendingPathComponent(names[i] + ".png"))
        }
        var u = utsname(); uname(&u); let model = withUnsafePointer(to: &u.machine) { $0.withMemoryRebound(to: CChar.self, capacity: 256) { String(cString: $0) } }
        let out: [String: Any] = ["model": model, "ios": UIDevice.current.systemVersion, "scale": UIScreen.main.scale, "results": measure()]
        try? JSONSerialization.data(withJSONObject: out, options: [.prettyPrinted, .sortedKeys]).write(to: dir.appendingPathComponent("result.json")); page = 0
      }
  }
}
@main struct RoshnaiTest: App { var body: some Scene { WindowGroup { Root().statusBarHidden() } } }
