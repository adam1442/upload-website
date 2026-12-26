# گزارش بازبینی پروفایلر Kekenik Code

مخزن: https://github.com/adam1442/Kekenik-Code — کامیت `ea19897`

> ⚠️ توکن گیت‌هابی که در گفتگو ارسال شد را باطل کنید.

## آمار

| شدت | تعداد |
|---|---|
| بحرانی | 3 |
| مهم | 7 |
| متوسط | 10 |
| جزئی | 7 |

## اولویت پیشنهادی رفع

1. **درستی و امنیت داده:** متغیر ROLL_FORWARD، سهمیه‌ی Snapshot، پاک‌سازی فایل در CLI، بسته شدن برنامه‌ی کاربر.
2. **کارکردهای خراب:** Snapshot هنگام ضبط، E_BUSY پس از لغو، سقف ۱ مگابایت.
3. **اعتبار نتایج:** Classify فریز، starvation در quick، انتظارهای غیر UI، داده‌های بی‌استفاده.
4. **پایداری و تجربه‌ی کاربر:** خطاهای launch و attach، صفحه‌ی Live، کارایی و cache، سپس ویژگی‌های جدید.

## مشکلات

### P-01 — برنامه‌ی تحت پروفایل روی نسخه‌ی اشتباه Runtime اجرا می‌شود

- **شدت:** بحرانی
- **لایه:** TypeScript + C#
- **اطمینان:** قطعی از روی کد
- **محل:** `SPAWN_ENV و LaunchedTarget.Start`
  - [src/features/profiler/host/transport.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/transport.ts)
  - [tools/ProfilerHost.Core/Capture/LaunchedTarget.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/LaunchedTarget.cs)

**شرح:** میزبان با `DOTNET_ROLL_FORWARD=LatestMajor` اجرا می‌شود. برنامه‌ی کاربر فرزند میزبان است و این متغیر را به ارث می‌برد. `LaunchedTarget` فقط `DOTNET_GCConserveMemory` و دو متغیر دیگر را حذف می‌کند.

**اثر:** در حالت launch، برنامه‌ی net8 روی آخرین Runtime نصب‌شده (مثلاً ۱۰) اجرا می‌شود. زمان‌بندی، GC و JIT با اجرای واقعی فرق می‌کند. پروفایل ضبط هم بر اساس نسخه‌ی درخواستی انتخاب شده، نه نسخه‌ای که واقعاً اجرا می‌شود.

**پیشنهاد رفع:** این متغیر را از `SPAWN_ENV` حذف کنید (در `ProfilerHost.csproj` از قبل `RollForward=LatestMajor` دارید). در `LaunchedTarget` هم همه‌ی متغیرهای تزریقی خود IDE را پاک کنید، مگر اینکه کاربر صریحاً در `p.Env` داده باشد.

```csharp
string[] ours = ["DOTNET_DiagnosticPorts", "DOTNET_EnableEventPipe", "DOTNET_GCConserveMemory",
    "DOTNET_ROLL_FORWARD", "DOTNET_DISABLE_GUI_ERRORS", "DOTNET_NOLOGO", "DOTNET_CLI_TELEMETRY_OPTOUT"];
foreach (var k in ours)
    if (p.Env?.ContainsKey(k) != true) info.Environment.Remove(k);
```

### P-02 — گرفتن Heap Snapshot هنگام ضبط همیشه با E_BUSY شکست می‌خورد

- **شدت:** بحرانی
- **لایه:** C# + TypeScript
- **اطمینان:** قطعی از روی کد
- **محل:** `HeavyWorkGate، SnapshotService.TakeAsync، snapshotOf`
  - [tools/ProfilerHost.Core/HostService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/HostService.cs)
  - [tools/ProfilerHost.Core/Heap/SnapshotService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Heap/SnapshotService.cs)
  - [src/features/profiler/session/service.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/session/service.ts)

**شرح:** `CaptureEngine` و `SnapshotService` یک `HeavyWorkGate` مشترک دارند. ضبط تا پایان گیت را نگه می‌دارد و `TakeAsync` هم `gate.Enter("heap snapshot")` می‌زند. ولی `snapshotOf` عمداً `sessionId` ضبط جاری را می‌فرستد، یعنی این سناریو قرار بوده کار کند.

**اثر:** اسنپ‌شات داخل جلسه و نشانگر آن روی تایم‌لاین عملاً غیرقابل دسترس است.

**پیشنهاد رفع:** گیت دو حالته بسازید تا اسنپ‌شاتِ همان PID هنگام ضبط مجاز باشد و تحلیل همچنان ممنوع بماند. هم‌زمان مراقب باشید `Recording.CompleteAsync` با `_session` قدیمی، `SnapshotIds` نوشته‌شده توسط اسنپ‌شات را پاک نکند (قبل از نوشتن، فایل را دوباره بخوانید و ادغام کنید). اگر این رفتار را نمی‌خواهید، دکمه را هنگام ضبط غیرفعال کنید.

### P-03 — Snapshot تنظیم سهمیه‌ی دیسک کاربر را نادیده می‌گیرد و می‌تواند جلسه‌ها را پاک کند

- **شدت:** بحرانی
- **لایه:** TypeScript + C#
- **اطمینان:** قطعی از روی کد
- **محل:** `takeHeapSnapshot و فراخوانی EnforceQuota`
  - [src/features/profiler/session/snapshot.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/session/snapshot.ts)
  - [tools/ProfilerHost.Core/Heap/SnapshotService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Heap/SnapshotService.cs)

**شرح:** درخواست `snapshot.take` مقدار `quotaMB` نمی‌فرستد و میزبان مقدار پیش‌فرض ۲۰۴۸ را اعمال می‌کند.

**اثر:** اگر کاربر سهمیه را مثلاً ۱۰ گیگابایت گذاشته باشد، با اولین اسنپ‌شات، جلسه‌های قدیمیِ همه‌ی پروژه‌ها تا سقف ۲ گیگابایت بی‌صدا حذف می‌شوند.

**پیشنهاد رفع:** مقدار تنظیم را همیشه ارسال کنید و در C# فیلد را اجباری کنید یا در نبود آن `EnforceQuota` اجرا نشود.

```ts
await client.request('snapshot.take', {
  pid, ...paths, sessionId, collectFirst: true,
  quotaMB: getSetting<number>('profiler.sessionQuotaMB') || 2048,
  ...snapshotModeParams(),
});
```

### P-04 — دسته‌بندی فریز، وضعیت running را بررسی نمی‌کند (خلاف توضیح خود کد)

- **شدت:** مهم
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `Classify`
  - [tools/ProfilerHost.Core/Analysis/Events/FreezeDetector.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/FreezeDetector.cs)

**شرح:** توضیح متد می‌گوید `Result` و awaiter فقط وقتی ترد در حال اجرا نیست حساب شوند، اما پارامتر `running` فقط در خط آخر استفاده شده. الگوی `System.Threading.Tasks.Task<` هر متدی از `Task<T>` را می‌گیرد و چون «بیرونی‌ترین دلیل برنده است»، کار CPU اجراشده از مسیر Task یا TaskAwaiter برچسب sync-over-async می‌خورد.

**اثر:** تشخیص غلط و پیشنهاد رفع گمراه‌کننده در صفحه‌ی Freezes.

**پیشنهاد رفع:** الگوهای وابسته به انتظار (`Task<`، `TaskAwaiter`، `get_Result`) را فقط برای `running == false` اعمال کنید و برای `Task<` به‌جای پیشوند کلی نام متدهای مسدودکننده را بنویسید. یک تست برای «کار CPU داخل continuation» اضافه کنید.

```csharp
var generic = p is "System.Threading.Tasks.Task<" or "System.Runtime.CompilerServices.TaskAwaiter"
    or "System.Threading.Tasks.Task`1.get_Result";
if (running && generic) continue;
if (key.StartsWith(p, StringComparison.Ordinal)) return kind;
```

### P-05 — در پروفایل quick، «هیچ نشانه‌ای از Thread Pool Starvation نیست» منفی کاذب است

- **شدت:** مهم
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `CaptureProfiles.Get و FindStarvation`
  - [tools/ProfilerHost.Core/Capture/CaptureProfiles.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/CaptureProfiles.cs)
  - [tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs)

**شرح:** کلیدواژه‌ی `Threading` فقط در `Waits` است (پروفایل‌های cpu و full). quick و memory و startup رویداد `PoolAdjustment` ندارند، ولی `FindStarvation` نبود داده را «بدون مشکل» گزارش می‌کند. quick پروفایل پیش‌فرض وقتی است که هدفی انتخاب نشده.

**اثر:** کاربر فکر می‌کند starvation ندارد، در حالی که اصلاً اندازه‌گیری نشده است.

**پیشنهاد رفع:** `Threading` را به `Basic` اضافه کنید (رویدادهای تنظیم pool کم‌حجم‌اند؛ سربار را اندازه بگیرید)، یا وقتی Providers جلسه این کلیدواژه را ندارد وضعیت «نامشخص» برگردانید. برای صفحه‌های CPU و Freeze در پروفایل memory (بدون نمونه‌بردار) هم «ضبط نشده» نشان دهید.

### P-06 — انتظارهای SemaphoreSlim و امثال آن فقط برای ترد UI دیده می‌شوند

- **شدت:** مهم
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `SampledLockWaits و Freezes`
  - [tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs)

**شرح:** ردیف‌های تخمینی صفحه‌ی Lock waits از `Freezes()` می‌آیند که فقط تردهای `IsUi` را می‌پاید و فقط فریزهای حداقل ۱۰۰ میلی‌ثانیه‌ای را. علاوه بر آن فیلتر متنی اعمال نمی‌شود، ردیف‌های تخمینی مرتب‌شده با بقیه ادغام نمی‌شوند و در آمار کل `LockInfo` نیستند.

**اثر:** در برنامه‌ی Console یا ASP.NET، گلوگاهِ `SemaphoreSlim`، `ReaderWriterLockSlim` یا `Mutex` در این صفحه کاملاً نامرئی است.

**پیشنهاد رفع:** نمونه‌های انتظار همه‌ی تردها را مستقیم از stack دسته‌بندی کنید (مستقل از تشخیص فریز)، تردهای بیکار pool را کنار بگذارید، و فهرست نهایی را یک‌جا مرتب کنید. برای .NET 9+ از رویدادهای WaitHandle استفاده کنید (مورد بعدی).

### P-07 — داده‌هایی که ضبط می‌شوند ولی هیچ‌وقت پردازش نمی‌شوند

- **شدت:** مهم
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `کلیدواژه‌ی WaitHandle، گزینه‌های NetworkEvents و GcSurvival`
  - [tools/ProfilerHost.Core/Capture/CaptureProfiles.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/CaptureProfiles.cs)
  - [tools/ProfilerHost.Core/Analysis/Cpu/TraceReader.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/TraceReader.cs)
  - [tools/ProfilerHost.Core/Analysis/Events/EventsBuilder.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/EventsBuilder.cs)

**شرح:** پروفایل full کلیدواژه‌ی `WaitHandle` را فعال می‌کند ولی `EventsBuilder` شناسه‌ی آن رویدادها را ندارد. `NetworkEvents` چهار provider شبکه را روشن می‌کند، اما `TraceReader` از providerهای پویا فقط `System.Runtime` را می‌خواند. رویدادهای GC survival هم پردازش نمی‌شوند.

**اثر:** سربار، حجم فایل و احتمال Lost Event بیشتر می‌شود و کاربر هیچ خروجی‌ای نمی‌بیند.

**پیشنهاد رفع:** تا زمانی که نمایشی برای آن‌ها ندارید غیرفعالشان کنید؛ یا رویدادهای `WaitHandleWaitStart/Stop` و HTTP/DNS/Socket را در `EventCache` ذخیره و در UI نمایش دهید.

### P-08 — لغو یک درخواست در حین تحلیل، درخواست بعدی را با E_BUSY خراب می‌کند

- **شدت:** مهم
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `LoadAsync و setFilter/cancel`
  - [tools/ProfilerHost.Core/Analysis/Cpu/CpuService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/CpuService.cs)
  - [src/features/profiler/host/cpuQueries.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/cpuQueries.ts)

**شرح:** با لغو، `WaitAsync(ct)` فوراً برمی‌گردد و `_lock` آزاد می‌شود، اما `Build` هنوز گیت را دارد (تبدیل ETLX قابل توقف نیست). درخواست بعدی cache پیدا نمی‌کند، Build تازه می‌سازد و `gate.Enter` خطای «A analysis is already running» می‌دهد. چون همان `ct` به Build داده شده، تغییر فیلتر تحلیل نیمه‌کاره را هم دور می‌ریزد.

**اثر:** با حرکت دادن بازه‌ی تایم‌لاین یا زدن Cancel و تلاش دوباره، خطای گیج‌کننده و شروع مجدد تحلیل رخ می‌دهد.

**پیشنهاد رفع:** وظیفه‌ی ساخت را به ازای هر پوشه‌ی جلسه نگه دارید و درخواست‌های بعدی منتظر همان Task بمانند. توکن ساخت را از توکن درخواست جدا کنید و فقط با لغو صریح تحلیل آن را متوقف کنید.

```csharp
if (_building is not { } b || b.Dir != dir)
    _building = b = (dir, Task.Run(() => Build(..., _buildCts.Token)));
await b.Task.WaitAsync(ct);   // cancel only stops waiting
```

### P-09 — صفحه‌های Freezes و تخصیص حافظه ممکن است از سقف ۱ مگابایت رد شوند

- **شدت:** مهم
- **لایه:** C# + TypeScript
- **اطمینان:** محتمل — نیاز به تست
- **محل:** `WriteAsync و uiFreezes({ limit: 200 })`
  - [tools/ProfilerHost.Core/Protocol/ProtocolServer.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Protocol/ProtocolServer.cs)
  - [src/features/profiler/views/freezes/FreezesView.tsx](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/views/freezes/FreezesView.tsx)
  - [tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs)

**شرح:** هر ردیف فریز تا ۲۰ فریم `MethodDto` کامل دارد (نام، نوع، RawName تا ۳۰۰ نویسه، مسیر فایل). با حدود چند ده فریز، پاسخ می‌تواند از ۱ مگابایت بگذرد و کل صفحه `E_TOO_LARGE` می‌گیرد. `alloc.callsites` هم ساختار مشابهی دارد.

**اثر:** دقیقاً وقتی برنامه بیشترین مشکل را دارد، صفحه باز نمی‌شود.

**پیشنهاد رفع:** stack را از فهرست حذف و با درخواست جداگانه برای ردیف انتخاب‌شده بگیرید، یا میزبان صفحه را بر اساس بایت کوتاه کند (مثل `cpu.flame` که `MaxFlameBytes` دارد).

### P-10 — توقف خودکار میزبان احتمالاً برنامه‌ی کاربر را هم می‌کشد

- **شدت:** مهم
- **لایه:** TypeScript + C#
- **اطمینان:** محتمل — نیاز به تست
- **محل:** `stop → kill → taskkill /T`
  - [src/features/profiler/host/client.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/client.ts)
  - [src/features/profiler/host/transport.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/transport.ts)
  - [src-tauri/src/process.rs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src-tauri/src/process.rs)

**شرح:** `stop()` پس از پاسخ `shutdown` بلافاصله `kill(true)` می‌زند و Rust با `taskkill /T` کل درخت را می‌بندد. برنامه‌ی launch‌شده توسط پروفایلر فرزند میزبان است. توضیح `LaunchedTarget` می‌گوید برنامه متعلق به کاربر است و نباید بسته شود.

**اثر:** پنل را ببندید و سه دقیقه بعد ممکن است برنامه‌ی در حال تست ناگهان بسته شود.

**پیشنهاد رفع:** تا وقتی برنامه‌ی launch‌شده زنده است `hold()` نگه دارید، یا پس از `shutdown` منتظر خروج طبیعی بمانید و در صورت گیر کردن فقط خود میزبان را ببندید (`tree=false`).

### P-11 — وصل نشدن برنامه در ۳۰ ثانیه ممکن است «Cancelled» گزارش شود

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** محتمل — نیاز به تست
- **محل:** `LaunchSuspendedAsync`
  - [tools/ProfilerHost.Core/Capture/Recording.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/Recording.cs)

**شرح:** `exited` و `connecting` هر دو با `timeout.Token` لغو می‌شوند. اگر `WhenAny` تسک لغوشده‌ی `exited` را برگرداند، `await exited` خطای `OperationCanceledException` می‌دهد و `ToError` آن را `E_CANCELLED` می‌کند، نه `E_NOT_DOTNET`.

**اثر:** پیام خطای گمراه‌کننده.

**پیشنهاد رفع:** برای انتظار خروج از `ct` اصلی استفاده کنید یا شرط را `exited.IsCompletedSuccessfully` بگذارید.

```csharp
var first = await Task.WhenAny(connecting, exited);
if (first == exited && exited.IsCompletedSuccessfully && !connecting.IsCompleted) { /* E_TARGET_EXITED */ }
```

### P-12 — رویدادهای ابتدای اجرا دیر تخلیه می‌شوند

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `LaunchSuspendedAsync و RunAsync`
  - [tools/ProfilerHost.Core/Capture/Recording.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/Recording.cs)

**شرح:** پس از `ResumeRuntime` ابتدا `GetProcessInfoAsync` (تا ۳ ثانیه) و ارسال رویداد وضعیت انجام می‌شود و خواندن `EventStream` تازه در `RunAsync` شروع می‌شود. ساعت ضبط هم همان‌جا start می‌خورد.

**اثر:** در پروفایل Startup احتمال پر شدن بافر و Lost Event بالا می‌رود و مدت ضبط کمتر از واقع ثبت می‌شود.

**پیشنهاد رفع:** تسک `CopyAsync` و `Stopwatch` را بلافاصله پیش از `ResumeRuntime` شروع کنید.

### P-13 — اتصال بلافاصله پس از اجرا، بدون تلاش مجدد

- **شدت:** متوسط
- **لایه:** TypeScript + C#
- **اطمینان:** محتمل — نیاز به تست
- **محل:** `launchInRunWindow و DiagnosticsIpc.GetProcessInfoAsync`
  - [src/features/profiler/session/service.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/session/service.ts)
  - [tools/ProfilerHost.Core/Capture/TargetInspector.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/TargetInspector.cs)

**شرح:** به‌محض مشخص شدن PID درخواست attach فرستاده می‌شود. اگر Runtime هنوز pipe تشخیصی را نساخته باشد، `Endpoint` مقدار null می‌دهد و فوراً `E_NOT_DOTNET` برمی‌گردد.

**اثر:** روی سیستم ضعیف، ضبط گاه‌وبیگاه با «برنامه .NET نیست» شکست می‌خورد.

**پیشنهاد رفع:** برای برنامه‌ای که خود IDE اجرا کرده، تا حدود ۵ ثانیه و تا وقتی پروسه زنده است هر ۱۰۰ میلی‌ثانیه تلاش کنید.

### P-14 — stdin برنامه باز می‌ماند و هیچ‌وقت نوشته نمی‌شود

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `RedirectStandardInput = true`
  - [tools/ProfilerHost.Core/Capture/LaunchedTarget.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/LaunchedTarget.cs)

**شرح:** برنامه‌ی Console که `ReadLine` صدا بزند برای همیشه منتظر می‌ماند و خروجی‌اش هم فقط در `app-output.log` است.

**اثر:** برنامه‌های تعاملی در حالت launch قابل پروفایل نیستند.

**پیشنهاد رفع:** یا بلافاصله `process.StandardInput.Close()` بزنید، یا برنامه را در پنجره‌ی Run با diagnostic port اجرا کنید تا ورودی و خروجی تعاملی داشته باشد.

### P-15 — پس از کرش میزبان، صفحه‌ی Live در حالت «Live» می‌ماند

- **شدت:** متوسط
- **لایه:** TypeScript
- **اطمینان:** قطعی از روی کد
- **محل:** `ProfilerHostClient.onExit`
  - [src/features/profiler/host/client.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/client.ts)
  - [src/features/profiler/store/liveStore.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/store/liveStore.ts)
  - [src/features/profiler/views/useLiveFeed.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/views/useLiveFeed.ts)

**شرح:** `onExit` فقط درخواست‌های معلق را رد می‌کند و `hostStore` را به‌روز می‌کند. هیچ `live.ended` منتشر نمی‌شود و `LiveFeed` وضعیت میزبان را دنبال نمی‌کند (برخلاف `recording.ts` که درست این کار را می‌کند).

**اثر:** نمودار متوقف می‌شود ولی کاربر دلیلش را نمی‌فهمد و اتصال مجدد هم انجام نمی‌شود.

**پیشنهاد رفع:** در `LiveFeed.attach` به `useProfilerHost` مشترک شوید و در `failed/stopped` وضعیت را `ended` کنید.

### P-16 — سقف رکوردها فقط ابتدای ضبط را نگه می‌دارد

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `MaxAllocations، MaxExceptions، MaxSamples`
  - [tools/ProfilerHost.Core/Analysis/Events/EventsBuilder.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/EventsBuilder.cs)
  - [tools/ProfilerHost.Core/Analysis/Cpu/CpuCacheBuilder.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/CpuCacheBuilder.cs)

**شرح:** پس از رسیدن به سقف (۳۰۰ هزار تخصیص، ۱۰۰ هزار استثنا، ۸ میلیون نمونه) بقیه دور ریخته می‌شوند. بنر `Capped` بازه‌ی پوشش داده‌شده را نمی‌گوید.

**اثر:** اگر مشکل در انتهای ضبط رخ دهد دیده نمی‌شود و نرخ‌ها پس از نقطه‌ی قطع صفر به نظر می‌آیند.

**پیشنهاد رفع:** نمونه‌برداری مخزنی (reservoir) با وزن‌دهی، یا تجمیع افزایشی بر اساس (نوع، stack، bucket زمانی). دست‌کم زمان قطع را ذخیره و روی تایم‌لاین نشان دهید.

### P-17 — تحلیل‌های سنگین تکراری و بدون cache

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `Freezes و DiffAsync`
  - [tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs)
  - [tools/ProfilerHost.Core/Analysis/Cpu/CpuService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/CpuService.cs)

**شرح:** `locks.list`، `timeline.markers` و `ui.freezes` هر بار تشخیص فریز را روی همه‌ی نمونه‌ها اجرا می‌کنند. هر درخواست `cpu.diff` (حتی صفحه‌بندی) دو cache را دوباره از دیسک بار می‌کند.

**اثر:** UI کند، به‌خصوص روی سیستم‌های ضعیفی که هدف پروژه‌اند؛ و چون `_lock` سراسری است بقیه‌ی صفحه‌ها هم منتظر می‌مانند.

**پیشنهاد رفع:** نتیجه‌ی `Freezes` را با کلید (threads, threshold, userModules) و `Shares` خط مبنا را با کلید (sessionId, filter) ذخیره کنید.

### P-18 — دستور CLI ممکن است فایل‌های نامربوط کاربر را حذف کند

- **شدت:** متوسط
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `RemoveTempFiles با مسیر --out`
  - [tools/ProfilerHost.Core/Store/SessionStore.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Store/SessionStore.cs)
  - [tools/ProfilerHost/Cli.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost/Cli.cs)

**شرح:** هنگام شروع ضبط همه‌ی فایل‌های `*.tmp` و `*.etlx` قدیمی‌تر از ۱۵ دقیقه تا عمق ۶ زیر `sessionsDir` حذف می‌شوند. در CLI این مسیر هر پوشه‌ای می‌تواند باشد (مثلاً `--out .`).

**اثر:** حذف داده‌ی کاربر.

**پیشنهاد رفع:** فقط داخل پوشه‌هایی که `session.json` یا `snapshot.json` دارند و فقط نام‌های شناخته‌شده (`session.json.tmp`، `capture.dmp.tmp`، `cpu.kca.etlx`) را حذف کنید.

### P-19 — حذف خودکار جلسه‌ها بی‌صدا و بین همه‌ی پروژه‌هاست

- **شدت:** متوسط
- **لایه:** C# + TypeScript
- **اطمینان:** قطعی از روی کد
- **محل:** `EnforceQuota`
  - [tools/ProfilerHost.Core/Store/SessionStore.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Store/SessionStore.cs)
  - [tools/ProfilerHost.Core/Capture/CaptureEngine.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/CaptureEngine.cs)

**شرح:** خروجیِ شناسه‌های حذف‌شده نادیده گرفته می‌شود. امکان نگه داشتن (Pin) وجود ندارد. جلسه‌ای که `session.json` آن خوانده نشود تاریخ خالی می‌گیرد و اولین قربانی است.

**اثر:** کاربر خط مبنای مقایسه را بدون اطلاع از دست می‌دهد.

**پیشنهاد رفع:** رویداد `sessions.evicted` بفرستید و اعلان نشان دهید؛ فیلد `Pinned` اضافه کنید؛ برای فایل ناخوانا از زمان پوشه استفاده کنید.

### P-20 — فیلتر «فقط کد من» در استثناها فقط روی ۳۰۰ ردیف اول است

- **شدت:** متوسط
- **لایه:** TypeScript
- **اطمینان:** قطعی از روی کد
- **محل:** `Exceptions و Locks`
  - [src/features/profiler/views/events/EventsView.tsx](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/views/events/EventsView.tsx)

**شرح:** فیلتر سمت کلاینت روی صفحه‌ی اول اعمال می‌شود و صفحه‌ی بعدی گرفته نمی‌شود. صفحه‌ی Locks هم روی ۱۰۰ ردیف بدون اعلام قطع می‌ماند.

**اثر:** ممکن است «استثنایی در کد شما نیست» نمایش داده شود در حالی که وجود دارد.

**پیشنهاد رفع:** `myCodeOnly` را به میزبان بفرستید و در `exceptions.group` اعمال کنید؛ با `total` و `offset` دکمه‌ی «بیشتر» اضافه کنید.

### P-21 — اصلاح تحلیل رویدادها روی cacheهای قدیمی اثر ندارد

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `EventCache.Version = 1`
  - [tools/ProfilerHost.Core/Analysis/Events/EventData.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/EventData.cs)

**شرح:** آخرین کامیت منطق `EventsBuilder` را تغییر داد (بستن contentionهای باز) ولی نسخه‌ی cache بالا نرفت.

**اثر:** جلسه‌های تحلیل‌شده‌ی قبلی همچنان نتیجه‌ی قدیم را نشان می‌دهند.

**پیشنهاد رفع:** `Version` را ۲ کنید و با هر تغییر منطق ساخت cache آن را بالا ببرید.

### P-22 — تشخیص Debug/Release برای سازنده‌ی دو bool اشتباه است

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `Inspect، DebuggableAttribute`
  - [tools/ProfilerHost.Core/Capture/TargetInspector.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/TargetInspector.cs)

**شرح:** عبارت `ReadBoolean() | ReadBoolean() && Offset == 4` اگر فقط JIT tracking روشن باشد هم debug برمی‌گرداند.

**اثر:** هشدار غلط «بیلد Debug است» (در حالت نادر).

**پیشنهاد رفع:** فقط مقدار دوم (`isJITOptimizerDisabled`) را ملاک بگیرید.

```csharp
else { blob.ReadBoolean(); disabled = blob.ReadBoolean(); }
```

### P-23 — نشانگر Snapshot روی تایم‌لاین جابه‌جاست

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `AtMs`
  - [tools/ProfilerHost.Core/Heap/SnapshotService.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Heap/SnapshotService.cs)
  - [tools/ProfilerHost.Core/Capture/Recording.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/Recording.cs)

**شرح:** `AtMs` از `CreatedUtc` (لحظه‌ی آماده‌سازی جلسه) حساب می‌شود، نه لحظه‌ی شروع trace.

**اثر:** نشانگر به اندازه‌ی زمان راه‌اندازی خطا دارد (پس از رفع مشکل E_BUSY آشکار می‌شود).

**پیشنهاد رفع:** `RecordingStartedUtc` را در `session.json` ذخیره کنید.

### P-24 — اشتراک Live پس از بسته شدن برنامه در میزبان باقی می‌ماند

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `Busy و live.ended`
  - [tools/ProfilerHost.Core/Capture/CaptureEngine.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/CaptureEngine.cs)
  - [tools/ProfilerHost.Core/Capture/LiveMonitor.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Capture/LiveMonitor.cs)
  - [src/features/profiler/store/liveStore.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/store/liveStore.ts)

**شرح:** با `live.ended` کلاینت `unsubscribe` نمی‌فرستد و میزبان `_live` را خالی نمی‌کند؛ پس `Busy` همیشه true است.

**اثر:** watchdog بیکاریِ میزبان دیگر فعال نمی‌شود و session آزاد نمی‌شود.

**پیشنهاد رفع:** LiveMonitor پایان خود را به CaptureEngine اطلاع دهد تا Dispose و null شود.

### P-25 — کد مرده و جدول‌های تکراری تشخیص انتظار

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `CpuViews.Timeline، Blocking و Rules`
  - [tools/ProfilerHost.Core/Analysis/Cpu/CpuViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/CpuViews.cs)
  - [tools/ProfilerHost.Core/Analysis/Cpu/WaitClassifier.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Cpu/WaitClassifier.cs)
  - [tools/ProfilerHost.Core/Analysis/Events/FreezeDetector.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/FreezeDetector.cs)

**شرح:** `timeline.series` همیشه به `RuntimeViews` می‌رود و نسخه‌ی `CpuViews` هرگز اجرا نمی‌شود. دو جدول دستیِ جدا برای متدهای مسدودکننده دارید که هم‌خوان نیستند (مثلاً HttpClient و SqlClient فقط در یکی).

**اثر:** یک نمونه در CPU «native» و در Freezes «I/O» می‌شود؛ نگهداری سخت‌تر.

**پیشنهاد رفع:** کد مرده را حذف و یک جدول مشترک (متد ← نوع انتظار) بسازید.

### P-26 — تحلیل starvation از تعداد هسته‌ی سیستم تحلیل‌کننده استفاده می‌کند

- **شدت:** جزئی
- **لایه:** C#
- **اطمینان:** قطعی از روی کد
- **محل:** `FindStarvation`
  - [tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/tools/ProfilerHost.Core/Analysis/Events/RuntimeViews.cs)

**شرح:** `Environment.ProcessorCount` هنگام تحلیل خوانده می‌شود، نه هنگام ضبط.

**اثر:** جلسه‌ی ضبط‌شده در CI یا سیستم دیگر نتیجه‌ی متفاوت می‌دهد.

**پیشنهاد رفع:** تعداد هسته را در `session.json` ذخیره کنید.

### P-27 — خطای نوشتن در stdin میزبان بلعیده می‌شود

- **شدت:** جزئی
- **لایه:** TypeScript
- **اطمینان:** قطعی از روی کد
- **محل:** `ProcessTransport.send`
  - [src/features/profiler/host/transport.ts](https://github.com/adam1442/Kekenik-Code/blob/ea19897ada243c8360fd837a8c8d3044234944f1/src/features/profiler/host/transport.ts)

**شرح:** `.catch(() => undefined)` باعث می‌شود درخواستِ ارسال‌نشده تا timeout (۱۵ ثانیه تا ۱۰ دقیقه) معلق بماند.

**اثر:** خطای دیرهنگام و نامفهوم.

**پیشنهاد رفع:** خطای write را به `finish()` بدهید تا درخواست‌های معلق فوراً رد شوند و لاگ ثبت شود.

## ویژگی‌ها و تغییرات پیشنهادی

### آرگومان، متغیر محیطی و launch profile (اولویت: زیاد)

- **چرا:** `recorder.ts` همیشه `args: null` و `env: null` می‌فرستد، در حالی که میزبان هر دو را پشتیبانی می‌کند.
- **پیشنهاد:** گزینه‌های Advanced و خواندن `launchSettings.json` (برای ASP.NET ضروری است).

### تشخیص UI در Avalonia، MAUI و WinUI (اولویت: زیاد)

- **چرا:** تشخیص ترد UI در `CpuCacheBuilder.Describe` فقط WPF و WinForms را می‌شناسد.
- **پیشنهاد:** الگوهای message loop این فریم‌ورک‌ها را به `Describe` و `IsPumpIdle` اضافه و با fixture تست کنید. تا آن زمان امکان انتخاب دستی ترد UI بدهید.

### نمای شبکه و I/O (اولویت: متوسط)

- **چرا:** گزینه‌ی `NetworkEvents` موجود است ولی خروجی ندارد.
- **پیشنهاد:** فهرست درخواست‌های HTTP با زمان DNS، TLS و پاسخ، متصل به stack و تایم‌لاین.

### رویدادهای WaitHandle در .NET 9+ (اولویت: متوسط)

- **چرا:** انتظار دقیق به‌جای تخمین از نمونه‌ها.
- **پیشنهاد:** پردازش `WaitHandleWaitStart/Stop` در `EventsBuilder` و ادغام با Lock waits.

### Pin و مدیریت فضای جلسه‌ها (اولویت: متوسط)

- **چرا:** حذف خودکار، داده‌ی مهم را از بین می‌برد.
- **پیشنهاد:** Pin، نمایش حجم مصرفی، اعلان پیش از حذف و خروجی گرفتن از جلسه.

### پیشرفت و لغو پس از توقف ضبط (اولویت: متوسط)

- **چرا:** `CountLostEvents` پس از ضبط کل trace را یک بار دیگر می‌خواند، بدون پیشرفت و لغو.
- **پیشنهاد:** شمارش lost را به مرحله‌ی تحلیل ببرید یا وضعیت «در حال نهایی‌سازی» نشان دهید.

### پشتیبانی از برنامه‌ی x86 روی میزبان x64 (اولویت: کم)

- **چرا:** اکنون `E_ARCH_MISMATCH` می‌دهد.
- **پیشنهاد:** انتشار میزبان x86 و انتخاب خودکار بر اساس معماری هدف.

## محدوده و روش بررسی

- خوانده شد: Capture، Store، ProtocolServer، HostService، CLI، تحلیل CPU و رویدادها، FreezeDetector، Symbols، SnapshotService، ClrMdSource؛ در TypeScript کلاینت و transport، recorder و recording، پرس‌وجوها، liveStore، تنظیمات و نماهای Freezes، Events و Live؛ و process.rs.
- بررسی نشد (یا فقط سطحی): موتور Insights، HeapViews و SnapshotBuilder و تشخیص Leak، بیشتر کامپوننت‌های React (CPU، Memory، GC)، ادغام با ادیتور، آموزش و onboarding، و تست‌ها. پس نبودن مشکل در این بخش‌ها به معنی سالم بودن آن‌ها نیست.
- کدی اجرا یا بیلد نشده است. «قطعی از روی کد» یعنی مسیر منطقی در سورس دیده می‌شود؛ «محتمل» به زمان‌بندی یا حجم داده بستگی دارد. قطعه‌کدها پیشنهادی‌اند و کامپایل نشده‌اند.
