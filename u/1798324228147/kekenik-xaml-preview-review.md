# گزارش بررسی عمیق پیش‌نمایش XAML — Kekenik Code

مخزن: https://github.com/adam1442/Kekenik-Code (main)

## خلاصه و روش بررسی

- معماری کلی خوب است: پردازهٔ رندر جدا، نشست مستقل برای هر فایل، بودجهٔ حافظه برای تصاویر، لغو درخواست‌های قدیمی و توقف میزبان در زمان بیکاری.
- ضعف‌های اصلی در سه جا است: (۱) رفتار روی سیستم ضعیف (مهلت ثابت، GC اجباری، ری‌استارت‌ها)، (۲) تازه نبودن منابع و دیکشنری‌ها، (۳) تفاوت خروجی با اجرای واقعی WPF.
- این بررسی **ایستا** است. برنامه، تست‌ها و میزبان WPF اجرا نشده‌اند. مواردی که با «نیازمند تست اجرایی» مشخص شده‌اند را پیش از رفع، بازتولید کنید.
- همهٔ فایل‌ها خوانده نشده‌اند. تمرکز روی مسیر رندر بوده است. فونت‌ها، خروجی تصویر، انتهای `Canvas.tsx`، تست‌ها و بخشی از فایل‌های میزبان کامل بررسی نشده‌اند.
- مکان هر مشکل با مسیر فایل و نام تابع آمده است (بدون شمارهٔ خط). تکه‌کدها پیشنهاد هستند و کامپایل نشده‌اند.
- **امنیت فوری:** توکن GitHub خود را در گفتگو ارسال کرده‌اید. همین حالا آن را در `Settings ▸ Developer settings ▸ Personal access tokens` باطل کنید. مخزن عمومی است و برای این بررسی از توکن استفاده نشد.

## فهرست مشکلات

| شناسه | اولویت | دسته | عنوان |
|---|---|---|---|
| XP-01 | P0 | کارایی سیستم ضعیف | مهلت رندر ثابت ۱۰ ثانیه است و زمان راه‌اندازی سرد را هم شامل می‌شود |
| XP-02 | P1 | کارایی سیستم ضعیف | قبل از هر رندر دو بار GC کامل و فشرده‌ساز اجرا می‌شود |
| XP-03 | P1 | کارایی سیستم ضعیف | محافظ حافظه می‌تواند بعد از هر رندر میزبان را ری‌استارت کند |
| XP-04 | P1 | تازگی داده | تغییرات ذخیره‌نشدهٔ App.xaml و دیکشنری‌ها در پیش‌نمایش دیده نمی‌شوند |
| XP-05 | P1 | تازگی داده | کش دیکشنری تغییر دیکشنری‌های تودرتو را تشخیص نمی‌دهد |
| XP-06 | P1 | دقت رندر | Window در درخت بصری نیست؛ Binding به AncestorType=Window کار نمی‌کند |
| XP-07 | P1 | دقت رندر | ElementName و استایل خود Window احتمالاً از دست می‌روند |
| XP-08 | P1 | تجربه کاربر | رد کردن تأیید بارگذاری DLL ذخیره نمی‌شود و پنجره تکرار می‌شود |
| XP-09 | P1 | دقت رندر | در حالت پیش‌فرض، ObjectDataProvider و XmlDataProvider حتی در پروژهٔ مورد اعتماد حذف می‌شوند |
| XP-10 | P1 | امنیت | مسیر UNC در XAML باعث اتصال شبکه می‌شود |
| XP-11 | P2 | امنیت | دو سیستم اعتماد موازی و پیام گمراه‌کننده |
| XP-12 | P2 | امنیت | sandbox فقط یک فهرست سیاه بر اساس نام عنصر است |
| XP-13 | P2 | چرخه عمر | میزبانِ بدون نمای باز ممکن است هرگز متوقف نشود |
| XP-14 | P2 | کارایی سیستم ضعیف | رندر تکراری برای محتوای بدون تغییر |
| XP-15 | P2 | تجربه کاربر | حالت Manual برای وابستگی‌ها، build و ری‌استارت رعایت نمی‌شود |
| XP-16 | P2 | تازگی داده | تغییر فایل‌ها بیرون از ویرایشگر پیش‌نمایش را به‌روز نمی‌کند |
| XP-17 | P2 | تجربه کاربر | انتخاب عنصر با هر رندر پاک می‌شود |
| XP-18 | P2 | تجربه کاربر | پس از ویرایش، کلیک روی تصویر قدیمی محل اشتباه را انتخاب می‌کند |
| XP-19 | P2 | دقت رندر | «۱۰۰٪» روی نمایشگر با مقیاس ۱۲۵/۱۵۰٪ اندازهٔ واقعی نیست |
| XP-20 | P2 | تجربه کاربر | Zoom In/Out منو در حالت Fit پرش می‌کند |
| XP-21 | P2 | کارایی سیستم ضعیف | در پروژهٔ build نشده، `dotnet msbuild` در هر رندر اجرا می‌شود |
| XP-22 | P2 | دقت رندر | انتخاب DLL فقط بر اساس جدیدترین زمان است |
| XP-23 | P2 | دقت رندر | رفتار d: با طراح Visual Studio فرق دارد |
| XP-24 | P2 | انتشار | شکست build میزبان باعث انتشار بدون پیش‌نمایش می‌شود |
| XP-25 | P3 | کارایی سیستم ضعیف | راه‌اندازی سرد میزبان قابل بهبود است |
| XP-26 | P3 | چرخه عمر | فایل‌های PNG موقت با ری‌استارت باقی می‌مانند |
| XP-27 | P3 | دقت رندر | محدودهٔ عناصر بریده‌شده (ScrollViewer) بیرون از ناحیهٔ دید ثبت می‌شود |
| XP-28 | P3 | کارایی سیستم ضعیف | حرکت ماوس بدون محدودسازی، همهٔ عناصر را پیمایش می‌کند |

## جزئیات مشکلات

### XP-01 [P0 — بحرانی] مهلت رندر ثابت ۱۰ ثانیه است و زمان راه‌اندازی سرد را هم شامل می‌شود

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/requestBuilder.ts → buildRequest (options)`
  - `src/features/xaml/preview/hostClient.ts → renderNow`
  - `tools/XamlPreviewHost/Host/HostServer.cs → ProcessCore / OnTimeout`

**مشکل:** `options.timeoutMs` هرگز ارسال نمی‌شود. میزبان مقدار ۱۰ ثانیه و کلاینت ۱۵ ثانیه را استفاده می‌کند. اولین رندر شامل JIT کتابخانه‌های WPF، کپی سایهٔ DLLها و بارگذاری App.xaml است.

**اثر:** روی HDD یا CPU ضعیف احتمال چرخهٔ «timeout ← کشتن میزبان ← دوباره راه‌اندازی سرد ← timeout» وجود دارد و پیش‌نمایش هرگز نمایش داده نمی‌شود.

**پیشنهاد رفع:** برای اولین رندر هر پردازه مهلت بلندتری بدهید، یک تنظیم کاربر اضافه کنید و پس از دو timeout پیاپی تلاش خودکار را متوقف کنید.

```ts
// requestBuilder.ts
options: {
  ...,
  timeoutMs: hostIsCold ? 60_000 : pvTimeoutSec() * 1000,  // setting + cold flag (both new)
}
```

### XP-02 [P1 — مهم] قبل از هر رندر دو بار GC کامل و فشرده‌ساز اجرا می‌شود

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/Renderer.cs → Release`

**مشکل:** در هر رندر `GC.Collect(2, Forced, blocking)` دو بار به همراه `WaitForPendingFinalizers` فراخوانی می‌شود و درخت‌های نشست‌های دیگر هم باید پیمایش شوند.

**اثر:** تأخیر و مصرف CPU اضافه در هر به‌روزرسانی، به‌ویژه در حالت «هنگام تایپ».

**پیشنهاد رفع:** GC را فقط هنگام عبور از آستانهٔ حافظه یا هر چند رندر اجرا کنید. اگر قفل ماندن فایل تصویر مهم است، تصاویر را با `BitmapCacheOption.OnLoad` بارگذاری کنید.

```csharp
if (had && Environment.WorkingSet > 300L * 1024 * 1024)
    GC.Collect(2, GCCollectionMode.Optimized, blocking: false);
```

### XP-03 [P1 — مهم] محافظ حافظه می‌تواند بعد از هر رندر میزبان را ری‌استارت کند

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Host/HostServer.cs → ApplyMemoryGuard`

**مشکل:** آستانه، مقدار مطلق ۴۵۰ مگابایت است. اگر مصرف پایهٔ یک پروژه با DLLهای بزرگ بیشتر از این باشد، هر پاسخ `restart` می‌گیرد. همچنین هر ۱۵۰ رندر یک ری‌استارت اجباری وجود دارد.

**اثر:** هر به‌روزرسانی تبدیل به راه‌اندازی سرد و کپی دوبارهٔ DLLها (تا ۳۰۰ مگابایت) می‌شود.

**پیشنهاد رفع:** آستانه را نسبت به مصرف پایهٔ پس از اولین رندر بسنجید و شمارندهٔ ۱۵۰ را فقط همراه با رشد واقعی حافظه اعمال کنید.

```csharp
baselineWs ??= ws;   // after the first render
if (ws > Math.Max(maxWs, baselineWs.Value + 200L * 1024 * 1024)) resp.Restart = true;
```

### XP-04 [P1 — مهم] تغییرات ذخیره‌نشدهٔ App.xaml و دیکشنری‌ها در پیش‌نمایش دیده نمی‌شوند

- **دسته:** تازگی داده
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/ResourceLoader.cs → AddFile`
  - `tools/XamlPreviewHost/Rendering/Renderer.cs → ApplyTheme`
  - `src/features/xaml/preview/requestBuilder.ts → unsavedBuffers / addSourceTypes`
  - `src/features/xaml/preview/manager.ts → onContent`

**مشکل:** `sourceBuffers` فقط برای بسط کنترل‌های پروژه استفاده می‌شود و آن هم وقتی `sourceTypes` خالی نباشد. `ResourceLoader` همیشه از دیسک می‌خواند. تایپ در دیکشنری، پیش‌نمایش فایل‌های وابسته را به‌روز نمی‌کند.

**اثر:** هنگام طراحی Style و Theme (پرکاربردترین حالت) کاربر تا ذخیره نکند تغییری نمی‌بیند.

**پیشنهاد رفع:** بافرهای ذخیره‌نشدهٔ XAML را همیشه ارسال کنید، `ResourceLoader` اول بافر را بخواند، کلید کش شامل هش بافر باشد و `onContent` وابسته‌ها را هم رندر کند.

```csharp
// ResourceLoader.Session.AddFile
string text = Buffers.TryGetValue(full, out var buffer)
    ? buffer
    : File.ReadAllText(full);
```

### XP-05 [P1 — مهم] کش دیکشنری تغییر دیکشنری‌های تودرتو را تشخیص نمی‌دهد

- **دسته:** تازگی داده
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/ResourceLoader.cs → Entry / AddFile`

**مشکل:** اعتبار ورودی کش فقط با زمان و اندازهٔ خود فایل بررسی می‌شود. اگر `Colors.xaml` تغییر کند، `Styles.xaml` کش‌شده همچنان مقادیر `StaticResource` قدیمی را نگه می‌دارد.

**اثر:** رنگ یا استایل قدیمی حتی بعد از ذخیره نمایش داده می‌شود و فقط با ری‌استارت میزبان درست می‌شود.

**پیشنهاد رفع:** امضای همهٔ وابستگی‌های مستقیم و غیرمستقیم را در `Entry` ذخیره و هنگام cache hit مقایسه کنید.

```csharp
public List<(string Path, long Ticks, long Length)> Deps = new();
bool fresh = hit.Deps.All(d => {
    var f = new FileInfo(d.Path);
    return f.Exists && f.LastWriteTimeUtc.Ticks == d.Ticks && f.Length == d.Length;
});
```

### XP-06 [P1 — مهم] Window در درخت بصری نیست؛ Binding به AncestorType=Window کار نمی‌کند

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/RootHost.cs → Create (case Window)`

**مشکل:** فقط `Content` به یک `ContentPresenter` منتقل می‌شود و خود Window در اجداد عناصر وجود ندارد.

**اثر:** الگوی رایج `RelativeSource={RelativeSource AncestorType=Window}` خالی می‌ماند. Triggerها و Template مربوط به Window هم اعمال نمی‌شوند.

**پیشنهاد رفع:** در نسخهٔ کوتاه‌مدت هشدار روشن بدهید. راه پایدار، ساخت یک کنترل جانشین (FakeWindow) با Template و خصوصیات Window و بازنویسی `AncestorType=Window` به آن است.

### XP-07 [P1 — مهم] ElementName و استایل خود Window احتمالاً از دست می‌روند

- **دسته:** دقت رندر
- **وضعیت:** نیازمند تست اجرایی
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/RootHost.cs → Create / CopyInherited`

**مشکل:** NameScope متعلق به Window به میزبان جدید منتقل نمی‌شود. برای استایل Window نیز فقط چند خصوصیت کپی می‌شود.

**اثر:** احتمال شکست Bindingهای `ElementName` و اعمال نشدن `Style TargetType=Window` از App.xaml.

**پیشنهاد رفع:** ابتدا با یک نمونه تست کنید. سپس NameScope را منتقل کنید و مقادیر را پس از اعمال استایل بخوانید.

```csharp
var scope = NameScope.GetNameScope(w);
if (scope != null) NameScope.SetNameScope(outer, scope);
```

### XP-08 [P1 — مهم] رد کردن تأیید بارگذاری DLL ذخیره نمی‌شود و پنجره تکرار می‌شود

- **دسته:** تجربه کاربر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/trust.ts → confirmAssemblyTrust`
  - `src/features/xaml/preview/manager.ts → runJob (askTrust)`
  - `src/features/xaml/preview/requestBuilder.ts → referencingDirs`

**مشکل:** فقط پاسخ مثبت ذخیره می‌شود و برای هر دلیلی غیر از `type` دوباره پرسیده می‌شود.

**اثر:** کاربری که «نه» گفته، با هر ذخیره، باز کردن تب یا تغییر تنظیم دوباره پنجرهٔ تأیید می‌بیند.

**پیشنهاد رفع:** پاسخ منفی را تا پایان نشست نگه دارید و فقط با دکمهٔ «Confirm…» دوباره بپرسید.

```ts
const declined = new Set<string>();
// confirmAssemblyTrust(root, explicit)
if (!explicit && declined.has(key(root))) return false;
if (!ok) declined.add(key(root));
```

### XP-09 [P1 — مهم] در حالت پیش‌فرض، ObjectDataProvider و XmlDataProvider حتی در پروژهٔ مورد اعتماد حذف می‌شوند

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/requestBuilder.ts → buildRequest (trusted:false)`
  - `tools/XamlPreviewHost/Rendering/XamlPreprocessor.cs → Denied`
  - `tools/XamlPreviewHost/Rendering/Renderer.cs → restrictive = !trusted`

**مشکل:** `trusted` فقط وقتی true می‌شود که بارگذاری DLL روشن باشد. پس «اعتماد به workspace» و «بارگذاری DLL» عملاً یکی شده‌اند.

**اثر:** ComboBoxهای متصل به enum از طریق `ObjectDataProvider` و دیکشنری‌های وابسته خراب می‌شوند.

**پیشنهاد رفع:** دو مقدار جدا بفرستید: `trusted` از سرویس اعتماد workspace و `loadAssemblies` از تنظیم کاربر. میزبان همین حالا برای بارگذاری هر دو را لازم می‌داند.

```ts
req.trusted = isTrusted();        // workspace trust
req.loadAssemblies = false;       // enabled separately, after confirmation
```

### XP-10 [P1 — مهم] مسیر UNC در XAML باعث اتصال شبکه می‌شود

- **دسته:** امنیت
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/PathResolver.cs → Resolve`

**مشکل:** مقادیری مانند `\\server\share\a.png` یا `file://server/...` مسیر rooted حساب می‌شوند و `File.Exists` روی آن‌ها اجرا می‌شود. این با ادعای «بدون دسترسی شبکه» ناسازگار است.

**اثر:** یک XAML مخرب می‌تواند اتصال SMB بسازد و احتمال نشت هش NTLM وجود دارد. اکنون فقط در workspace مورد اعتماد رخ می‌دهد.

**پیشنهاد رفع:** همهٔ مسیرهای UNC را قبل از هر دسترسی به فایل، مانند http رد کنید. همین بررسی را برای دیکشنری‌ها و فونت‌ها هم انجام دهید.

```csharp
if (v.StartsWith(@"\\") || v.StartsWith("//") ||
    (Uri.TryCreate(v, UriKind.Absolute, out var u) && u.IsUnc))
    return new ResolveResult(ResolveKind.Network, null, null);
```

### XP-11 [P2 — متوسط] دو سیستم اعتماد موازی و پیام گمراه‌کننده

- **دسته:** امنیت
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/hostClient.ts → start`
  - `src/features/xaml/preview/trust.ts`

**مشکل:** `start` در Restricted Mode کل پیش‌نمایش را غیرفعال می‌کند و می‌گوید DLLها بارگذاری می‌شوند، در حالی که بارگذاری پیش‌فرض خاموش است. توضیح `trust.ts` هم می‌گوید سیستم اعتماد وجود ندارد.

**اثر:** کاربر حتی XAML ساده را نمی‌بیند و علت را اشتباه متوجه می‌شود.

**پیشنهاد رفع:** تصمیم مشخص بگیرید: یا حالت محدود را با sandbox و بدون DLL اجازه دهید (پس از رفع موارد امنیتی)، یا پیام را اصلاح و دو سیستم را یکی کنید.

### XP-12 [P2 — متوسط] sandbox فقط یک فهرست سیاه بر اساس نام عنصر است

- **دسته:** امنیت
- **وضعیت:** نیازمند تست اجرایی
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/XamlPreprocessor.cs → Denied / Walk`
  - `tools/XamlPreviewHost/Rendering/TypeResolver.cs → AssembliesFor`

**مشکل:** `AssembliesFor` هر اسمبلی نام‌برده‌شده را بارگذاری می‌کند. ساختارهایی مانند `x:FactoryMethod` و `x:Static` در فهرست سیاه نیستند. مستندات خود پروژه هم می‌گوید این sandbox واقعی نیست.

**اثر:** ممکن است در حالت نامطمئن متد دلخواه فراخوانی شود.

**پیشنهاد رفع:** برای حالت نامطمئن از فهرست سفید فضای‌نام‌ها استفاده کنید، `x:FactoryMethod`، `x:Arguments` و اسمبلی‌های ناشناخته را حذف کنید و تست امنیتی بنویسید.

### XP-13 [P2 — متوسط] میزبانِ بدون نمای باز ممکن است هرگز متوقف نشود

- **دسته:** چرخه عمر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/hostClient.ts → setVisible / test / diagnostics / start`

**مشکل:** تایمر بیکاری فقط در `setVisible(false)` و وقتی پردازه موجود باشد ساخته می‌شود. «Test host»، «Diagnostics» یا بستن پنل پیش از پایان راه‌اندازی، میزبان را بدون تایمر رها می‌کند.

**اثر:** مصرف دائمی RAM؛ برخلاف هدف سیستم ضعیف.

**پیشنهاد رفع:** یک تابع `armIdleTimer` بسازید و پس از پایان راه‌اندازی و هر درخواست، وقتی `visible=false` است صدا بزنید.

```ts
private armIdleTimer() {
  if (this.idleTimer) clearTimeout(this.idleTimer);
  this.idleTimer = !this.visible && this.t
    ? setTimeout(() => void this.stop('idle'), pvIdleMinutes() * 60_000)
    : null;
}
```

### XP-14 [P2 — متوسط] رندر تکراری برای محتوای بدون تغییر

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/manager.ts → onSaved / request / runJob`

**مشکل:** در حالت تایپ، ذخیره پس از رندر دوباره همان محتوا را رندر می‌کند. برگشت با undo به حالت تمیز هم «ذخیره» حساب می‌شود.

**اثر:** CPU و پرش تصویر بی‌دلیل.

**پیشنهاد رفع:** هش درخواست (متن، تنظیمات نما، زمان تغییر وابستگی‌ها) را نگه دارید و اگر برابر بود رندر نکنید. Refresh دستی استثنا باشد.

### XP-15 [P2 — متوسط] حالت Manual برای وابستگی‌ها، build و ری‌استارت رعایت نمی‌شود

- **دسته:** تجربه کاربر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/manager.ts → onSaved / onBuilt / onRestart`

**مشکل:** `effectiveMode` فقط برای خود فایل بررسی می‌شود. ذخیرهٔ دیکشنری در حالت دستی هم رندر می‌کند.

**اثر:** رفتار خلاف تنظیم کاربر.

**پیشنهاد رفع:** در حالت دستی فقط `stale = true` بگذارید و نشان «قدیمی» نمایش دهید.

```ts
if (this.effectiveMode(m.path) === 'manual')
  patchSession(m.key, { stale: true }, this.reg);
else this.request(m.key, 'dependency');
```

### XP-16 [P2 — متوسط] تغییر فایل‌ها بیرون از ویرایشگر پیش‌نمایش را به‌روز نمی‌کند

- **دسته:** تازگی داده
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/runtime.ts → createEditorDocSource (onSaved)`
  - `src/features/xaml/preview/manager.ts`

**مشکل:** وابستگی‌ها فقط با رویدادهای اسناد ویرایشگر دنبال می‌شوند. تغییر با git، ابزار بیرونی یا تغییر تصویر و فونت دیده نمی‌شود.

**اثر:** پیش‌نمایش قدیمی پس از تعویض branch.

**پیشنهاد رفع:** به watcher فایل‌سیستم برای `deps` و `sources` مشترک شوید و رویدادها را debounce کنید.

### XP-17 [P2 — متوسط] انتخاب عنصر با هر رندر پاک می‌شود

- **دسته:** تجربه کاربر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/manager.ts → apply`

**مشکل:** `selectedUid` و `hoverUid` همیشه null می‌شوند.

**اثر:** در حالت تایپ، انتخاب و breadcrumb دائماً می‌پرد.

**پیشنهاد رفع:** محل عنصر انتخاب‌شده در منبع (یا x:Name) را نگه دارید و پس از رندر، uid معادل را دوباره پیدا کنید. uidهای `kkN` ترتیبی‌اند و نباید مستقیم مقایسه شوند.

### XP-18 [P2 — متوسط] پس از ویرایش، کلیک روی تصویر قدیمی محل اشتباه را انتخاب می‌کند

- **دسته:** تجربه کاربر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/manager.ts → reveal / applyCaret / elementText`

**مشکل:** source map مختصات زمان رندر است. مستندات هم این محدودیت را ذکر کرده. `elementText` می‌تواند متن اشتباه کپی کند.

**اثر:** انتخاب و کپی نادرست، به‌خصوص در حالت On save.

**پیشنهاد رفع:** محدوده‌ها را هنگام رندر به decorationهای Monaco تبدیل کنید تا با ویرایش جابه‌جا شوند.

### XP-19 [P2 — متوسط] «۱۰۰٪» روی نمایشگر با مقیاس ۱۲۵/۱۵۰٪ اندازهٔ واقعی نیست

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/Canvas.tsx → baseW / baseH`
  - `src/features/xaml/preview/settings.ts → pvDefaultDpi`
  - `src/features/xaml/preview/requestBuilder.ts → dpi`

**مشکل:** تصویر با ۹۶ DPI ساخته و اندازهٔ آن بر `devicePixelRatio` تقسیم می‌شود. زوم بالا هم بیت‌مپ را کش می‌دهد و تار می‌کند.

**اثر:** در مقیاس ۱۵۰٪، پیش‌نمایش حدود دوسوم اندازهٔ برنامهٔ واقعی است.

**پیشنهاد رفع:** DPI رندر را از `dpr` (و در صورت نیاز از زوم) بگیرید. روی سیستم ضعیف سقف بگذارید و زوم را با debounce دوباره رندر کنید.

```ts
const renderDpi = 96 * Math.min(2, window.devicePixelRatio || 1) * view.dpi / 100;
```

### XP-20 [P2 — متوسط] Zoom In/Out منو در حالت Fit پرش می‌کند

- **دسته:** تجربه کاربر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/Toolbar.tsx → zoomMenu`

**مشکل:** منو از `v.zoom` ذخیره‌شده استفاده می‌کند، نه زوم مؤثر فعلی. صفحه‌کلید در `Canvas.tsx` درست عمل می‌کند.

**اثر:** انتخاب Zoom In ممکن است تصویر را کوچک‌تر کند.

**پیشنهاد رفع:** زوم مؤثر را در کنار `stageSizes` منتشر کنید و منو و صفحه‌کلید از یک تابع مشترک استفاده کنند.

### XP-21 [P2 — متوسط] در پروژهٔ build نشده، `dotnet msbuild` در هر رندر اجرا می‌شود

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/requestBuilder.ts → findOutputAssembly`

**مشکل:** اگر بارگذاری DLL روشن و خروجی پیدا نشود، هر رندر (حتی هنگام تایپ) یک پردازه با مهلت ۲۵ ثانیه می‌سازد. در حالت عادی هم پوشهٔ bin هر بار پیمایش می‌شود.

**اثر:** کندی شدید و پردازه‌های پی‌درپی.

**پیشنهاد رفع:** نتیجه (حتی منفی) را تا تغییر csproj یا پایان build کش کنید.

```ts
const asmCache = new Map<string, string | null>();  // key: csproj
BuildService.onDidFinish(() => asmCache.clear());
```

### XP-22 [P2 — متوسط] انتخاب DLL فقط بر اساس جدیدترین زمان است

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/requestBuilder.ts → findOutputAssembly`
  - `tools/XamlPreviewHost/Rendering/AssemblyContext.cs → CopyDirectory`

**مشکل:** در پروژهٔ چندهدفه ممکن است خروجی net48 انتخاب شود. کپی سایه فقط `*.dll` سطح اول را می‌برد و پوشهٔ `runtimes` و `deps.json` را نادیده می‌گیرد.

**اثر:** خطای بارگذاری برای پروژه‌های چندهدفه یا بسته‌های دارای DLL بومی.

**پیشنهاد رفع:** TFM مدرن سازگار را ترجیح دهید، برای وابستگی‌ها از `AssemblyDependencyResolver` استفاده کنید و برای .NET Framework پیام روشن بدهید.

### XP-23 [P2 — متوسط] رفتار d: با طراح Visual Studio فرق دارد

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/XamlPreprocessor.Attrs.cs → Promotable / HandleDesign`

**مشکل:** مقدار `d:` فقط وقتی اعمال می‌شود که خصوصیت واقعی وجود نداشته باشد، در حالی که طراح VS آن را جایگزین می‌کند. فقط ۶ خصوصیت پشتیبانی می‌شود و `d:Visibility`، `d:Background` و `d:SampleData` نادیده می‌مانند.

**اثر:** داده و ظاهر زمان طراحی ناقص است.

**پیشنهاد رفع:** خصوصیت واقعی را حذف و مقدار `d:` را جایگزین کنید و همهٔ خصوصیات قابل‌تنظیم عنصر را پشتیبانی کنید.

```csharp
var real = n.Attr(al);
if (real != null) RemoveAttr(real);   // design value wins
edits.Add(new Edit(a.NameStart, a.NameEnd - a.NameStart, al));
// note: the attribute walk must not also edit 'real' (overlapping edits)
```

### XP-24 [P2 — متوسط] شکست build میزبان باعث انتشار بدون پیش‌نمایش می‌شود

- **دسته:** انتشار
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `.github/workflows/build-windows-portable.yml → Build XAML preview host (continue-on-error)`

**مشکل:** مرحلهٔ ساخت اختیاری است و ZIP بدون `tools/xaml-preview` هم موفق اعلام می‌شود. در `release-windows-portable.yml` هم همین موضوع را بررسی کنید.

**اثر:** کاربر با پیام «Preview host not found» روبه‌رو می‌شود.

**پیشنهاد رفع:** `continue-on-error` را حذف و وجود exe و اجرای `--selftest` را الزامی کنید.

```yaml
- name: Verify preview host
  shell: pwsh
  run: |
    if (-not (Test-Path dist-portable/tools/xaml-preview/XamlPreviewHost.exe)) { throw 'preview host missing' }
```

### XP-25 [P3 — کم] راه‌اندازی سرد میزبان قابل بهبود است

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** نیازمند تست اجرایی
- **مکان:**
  - `tools/XamlPreviewHost/XamlPreviewHost.csproj`

**مشکل:** گزینهٔ `PublishReadyToRun` تنظیم نشده است.

**اثر:** JIT بیشتر در اولین رندر.

**پیشنهاد رفع:** ReadyToRun را فعال و زمان اولین رندر را قبل و بعد اندازه بگیرید (حجم فایل بیشتر می‌شود).

```xml
<PublishReadyToRun>true</PublishReadyToRun>
```

### XP-26 [P3 — کم] فایل‌های PNG موقت با ری‌استارت باقی می‌مانند

- **دسته:** چرخه عمر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/Renderer.cs → tempFiles / Dispose`
  - `src/features/xaml/preview/requestBuilder.ts → ensureTempDir`

**مشکل:** میزبان سه فایل آخر را نگه می‌دارد و در `Dispose` حذف نمی‌کند. در فایل‌های بررسی‌شده پاک‌سازی دیگری دیده نشد.

**اثر:** پوشهٔ `xaml-preview-tmp` به‌تدریج پر می‌شود.

**پیشنهاد رفع:** در `Dispose` حذف کنید و هنگام شروع برنامه فایل‌های قدیمی پوشه را پاک کنید.

```csharp
while (tempFiles.Count > 0) { try { File.Delete(tempFiles.Dequeue()); } catch { } }
```

### XP-27 [P3 — کم] محدودهٔ عناصر بریده‌شده (ScrollViewer) بیرون از ناحیهٔ دید ثبت می‌شود

- **دسته:** دقت رندر
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `tools/XamlPreviewHost/Rendering/HitTester.cs → ElementMapper.Collect`

**مشکل:** `TransformBounds` بدون در نظر گرفتن Clip اجداد استفاده می‌شود.

**اثر:** کادر و انتخاب روی عناصری که در تصویر دیده نمی‌شوند.

**پیشنهاد رفع:** مستطیل هر عنصر را با محدودهٔ clip اجداد تقاطع دهید و موارد خالی را حذف کنید.

### XP-28 [P3 — کم] حرکت ماوس بدون محدودسازی، همهٔ عناصر را پیمایش می‌کند

- **دسته:** کارایی سیستم ضعیف
- **وضعیت:** تأیید از روی کد
- **مکان:**
  - `src/features/xaml/preview/Canvas.tsx → onMove`
  - `src/features/xaml/preview/store.ts → uidAtPoint`

**مشکل:** تا ۵۰۰۰ عنصر در هر `pointermove` فیلتر و مرتب می‌شوند.

**اثر:** لگ hover روی صفحه‌های بزرگ.

**پیشنهاد رفع:** با `requestAnimationFrame` محدود کنید و فقط کوچک‌ترین مورد را در یک حلقه پیدا کنید.

## ویژگی‌ها و تغییرات پیشنهادی

### [P1] حالت «سیستم ضعیف» برای پیش‌نمایش

DPI کمتر هنگام تایپ و کیفیت کامل پس از مکث، debounce تطبیقی بر اساس `elapsedMs`، یک نشست در حافظه و مهلت بلندتر.

**مکان:** `src/features/xaml/preview/settings.ts، requestBuilder.ts`

### [P1] گرم‌کردن میزبان پس از باز شدن اولین XAML

اختیاری و خاموش در حالت صرفه‌جویی؛ همراه با نمایش مرحلهٔ راه‌اندازی به جای «Rendering…».

**مکان:** `src/features/xaml/preview/register.ts، hostClient.ts`

### [P1] پیش‌نمایش زندهٔ دیکشنری و Theme

گراف وابستگی و رندر وابسته‌ها از روی بافر.

**مکان:** `src/features/xaml/preview/manager.ts، tools/XamlPreviewHost/Rendering/ResourceLoader.cs`

### [P1] تست تصویری روی Windows واقعی

اگر پوشش داده نشده‌اند: ElementName، AncestorType=Window، تغییر دیکشنری تودرتو، UNC، متن فارسی RTL، و سنجش زمان اولین رندر.

**مکان:** `tools/XamlPreviewHost.Tests و ci-check.yml`

### [P2] پنل Inspector و Properties

ActualWidth/Height، Margin، منبع مقدار هر خصوصیت با `DependencyPropertyHelper.GetValueSource`. در مستندات رزرو شده ولی پیاده نشده است.

**مکان:** `tools/XamlPreviewHost/Host/HostServer.cs (inspect جدید)، src/features/xaml/preview/protocol.ts`

### [P2] گزارش خطای Binding

جمع‌آوری `PresentationTraceSources.DataBindingSource` و نمایش در Problems با پرش به منبع.

**مکان:** `tools/XamlPreviewHost/Rendering/Renderer.cs`

### [P2] داده و حالت زمان طراحی

`d:DataContext` برای DataTemplate، `d:SampleData`، آیتم‌های نمونهٔ ItemsControl و انتخاب VisualState / IsEnabled / IsMouseOver.

**مکان:** `tools/XamlPreviewHost/Rendering/XamlPreprocessor.Attrs.cs، RootHost.cs`

### [P2] ویرایش بصری سبک

تغییر Margin و اندازه با کشیدن، راهنمای Grid.Row/Column و درج کنترل از Toolbox. تغییر باید فقط همان attribute را در متن ویرایش کند.

**مکان:** `src/features/xaml/preview/Canvas.tsx، isolate.ts`

### [P3] قاب شبیه‌سازی‌شدهٔ پنجره

نوار عنوان و آیکن اختیاری برای نزدیک شدن به ظاهر واقعی.

**مکان:** `tools/XamlPreviewHost/Rendering/RootHost.cs`

### [P3] مقایسهٔ چند اندازه و Theme

فقط به درخواست کاربر، چون هزینهٔ رندر دارد.

**مکان:** `src/features/xaml/preview/PreviewView.tsx`

## ترتیب پیشنهادی اجرا

- **گام ۱ — پایداری و امنیت:** مهلت رندر، مسیر UNC، تأیید تکراری، تفکیک trusted از loadAssemblies، الزام میزبان در انتشار
- **گام ۲ — سرعت:** GC اجباری، محافظ حافظه، حذف رندر تکراری، کش خروجی msbuild، تایمر بیکاری
- **گام ۳ — درستی خروجی:** بافرهای ذخیره‌نشده، کش دیکشنری، Window و NameScope، ویژگی‌های d:، DPI
- **گام ۴ — امکانات:** حالت سیستم ضعیف، خطاهای Binding، Inspector، ویرایش بصری
