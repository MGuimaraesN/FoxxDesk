# Android recovery sources

Derived from RustDesk 1.5.4 (`flutter/android/app/src/main/kotlin/`), licensed under AGPL-3.0 as in LICENCE. Kotlin application namespace migrated to `com.foxxdesk`, with rebranding matching the V35.1 script for its original target files. JNI namespace `ffi.FFI` and `System.loadLibrary("rustdesk")` are intentionally preserved. The installer uses these files only when corresponding application files are missing, and validates existing files without overwriting local customizations. Do not use on a different upstream version.
