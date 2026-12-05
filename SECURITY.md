# Security

## Reporting a vulnerability

Please don't open a public issue for a security problem. Report it privately on GitHub instead: on this repository, open **Security**, then **Report a vulnerability**. Only the maintainer sees it.

Tell us what you found, how to reproduce it, and which Cupcake version you used (right-click Cupcake: the version is at the top of her menu). We reply as soon as we can and credit you in the release notes if you like.

## Supported versions

Only the latest release gets security fixes. Cupcake checks GitHub once a day and offers the update from her menu (**Update to vX**). Your settings and undo history are kept.

## How updates work

- Cupcake asks `api.github.com` for this repository's latest release (no account, nothing about you is sent). Drafts and pre-releases are ignored.
- When you click **Update** and say yes, she downloads `Cupcake-setup.exe` and `SHA256SUMS.txt` from that release over HTTPS, and deletes the download if its SHA-256 doesn't match.
- She then runs the installer quietly and closes. The installer replaces her files and starts her again.
- Like the manual check below, the SHA-256 catches a damaged or altered download. It does not prove who published the release, so keep your GitHub account (which can publish releases) secured with two-factor authentication.
- Switch off automatic checks in **Updates > Check automatically (daily)**.

## Getting Cupcake safely

- Download Cupcake only from [the releases page](https://github.com/9i-f/cupcake/releases).
- Every release is built in the open by GitHub Actions from the source in this repository, and lists the SHA-256 of its installer in `SHA256SUMS.txt`. To check a download, run this in PowerShell and compare the result with the release page:

  ```powershell
  Get-FileHash .\Cupcake-setup.exe
  ```

- The installer isn't code-signed yet, so Windows may warn about an unknown publisher. The SHA-256 check shows that your file is the one GitHub built. It does not prove who published it.

## What Cupcake does with your data

See [Privacy](README.md#privacy) in the README. In short: Cupcake only goes online to check GitHub for updates and, when you agree, download them. Clipboard history stays in memory and is never written to disk. Settings and undo history stay on your PC.

## What Cupcake can touch

- **Files:** only inside your Desktop and Downloads folders, and only after you confirm a clean. She moves files into folders next to them and never deletes anything. Undo moves them back.
- **Desktop icons:** she moves Explorer's desktop icons while carrying them. Nothing else in Explorer is changed.
- **Clipboard:** read to keep the history, written only when you pick an entry.
- **System readings:** CPU, RAM, battery and idle time, read through the Windows API.

## Libraries

Cupcake is written in Python and uses only its standard library (tkinter and Tcl/Tk for windows, ctypes for the Windows API). Releases are packaged with PyInstaller and installed with Inno Setup. A problem in one of those is best reported to that project too. Cupcake ships their fixes in its next release.

---

## الأمان

### الإبلاغ عن ثغرة أمنية

لا تفتح بلاغًا عامًا (Issue) عن مشكلة أمنية. أبلغ عنها بشكل خاص على GitHub: افتح **Security** في هذا المستودع، ثم **Report a vulnerability**. لا يراها إلا المشرف على المشروع.

اذكر ما وجدته، وكيف يمكن تكرار المشكلة، ورقم إصدار Cupcake الذي استخدمته (انقر على Cupcake بزر الفأرة الأيمن، وستجد الإصدار أعلى القائمة). سنرد بأسرع ما يمكن، ونذكر اسمك في ملاحظات الإصدار إن أردت.

### الإصدارات المدعومة

لا تصل الإصلاحات الأمنية إلا إلى أحدث إصدار. يتحقق Cupcake من GitHub مرة يوميًا ويعرض التحديث في قائمته، ويتحقق من بصمة SHA-256 للملف قبل تثبيته. تبقى إعداداتك وسجل التراجع كما هي.

### تنزيل Cupcake بأمان

- نزّل Cupcake من [صفحة الإصدارات](https://github.com/9i-f/cupcake/releases) فقط.
- يُبنى كل إصدار علنًا عبر GitHub Actions من الشيفرة الموجودة في هذا المستودع، ويُرفق معه ملف `SHA256SUMS.txt` الذي يحتوي على بصمة SHA-256 للمثبّت. للتحقق من الملف، شغّل هذا الأمر في PowerShell وطابق النتيجة مع صفحة الإصدار:

  ```powershell
  Get-FileHash .\Cupcake-setup.exe
  ```

- المثبّت غير موقّع رقميًا بعد، لذا قد يحذّرك ويندوز من ناشر غير معروف. مطابقة البصمة تثبت أن ملفك هو نفسه الذي بناه GitHub، لكنها لا تثبت هوية الناشر.

### بياناتك

لا يتصل Cupcake بالإنترنت إلا للتحقق من التحديثات على GitHub ولتنزيلها بعد موافقتك. سجل الحافظة يبقى في الذاكرة فقط ولا يُحفظ على القرص، والإعدادات وسجل التراجع تبقى على جهازك.
