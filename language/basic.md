# Belajar Pemrograman LLVM IR untuk Pemula

> Panduan dasar memahami dan menulis program menggunakan LLVM Intermediate Representation (LLVM IR), mulai dari nol hingga membuat program sederhana.

**Versi Dokumentasi:** 1.0.0  
**Bahasa:** Indonesia  
**Tingkat:** Pemula  
**Target:** LLVM 15+  
**Ekstensi File:** `.ll`  
**Lisensi Dokumentasi:** MIT

---

## Daftar Isi

1. [Pengenalan LLVM](#1-pengenalan-llvm)
2. [Cara Kerja LLVM](#2-cara-kerja-llvm)
3. [Instalasi LLVM](#3-instalasi-llvm)
4. [Peralatan LLVM](#4-peralatan-llvm)
5. [Program Pertama](#5-program-pertama)
6. [Struktur Dasar LLVM IR](#6-struktur-dasar-llvm-ir)
7. [Komentar](#7-komentar)
8. [Tipe Data](#8-tipe-data)
9. [Variabel dan Konstanta](#9-variabel-dan-konstanta)
10. [Operator Aritmatika](#10-operator-aritmatika)
11. [Operator Perbandingan](#11-operator-perbandingan)
12. [Operator Logika dan Bitwise](#12-operator-logika-dan-bitwise)
13. [Manajemen Memori Dasar](#13-manajemen-memori-dasar)
14. [Pointer](#14-pointer)
15. [Percabangan](#15-percabangan)
16. [Perulangan](#16-perulangan)
17. [Fungsi](#17-fungsi)
18. [Array](#18-array)
19. [String](#19-string)
20. [Struct](#20-struct)
21. [Konversi Tipe Data](#21-konversi-tipe-data)
22. [Static Single Assignment](#22-static-single-assignment)
23. [PHI Node](#23-phi-node)
24. [Input dan Output](#24-input-dan-output)
25. [Manajemen Memori Dinamis](#25-manajemen-memori-dinamis)
26. [Membuat Program Kalkulator](#26-membuat-program-kalkulator)
27. [Kompilasi dan Eksekusi](#27-kompilasi-dan-eksekusi)
28. [Optimasi Program](#28-optimasi-program)
29. [Mengubah Bahasa C Menjadi LLVM IR](#29-mengubah-bahasa-c-menjadi-llvm-ir)
30. [Kesalahan Umum](#30-kesalahan-umum)
31. [Struktur Project](#31-struktur-project)
32. [Latihan](#32-latihan)
33. [Cheat Sheet](#33-cheat-sheet)
34. [Roadmap Pembelajaran](#34-roadmap-pembelajaran)
35. [Referensi](#35-referensi)

---

# 1. Pengenalan LLVM

## 1.1 Apa Itu LLVM?

LLVM adalah sebuah infrastruktur compiler yang menyediakan berbagai
teknologi untuk membangun compiler, melakukan optimasi program,
dan menghasilkan kode mesin.

LLVM awalnya merupakan singkatan dari:

> Low Level Virtual Machine

Namun, saat ini LLVM digunakan sebagai nama proyek dan tidak lagi
terbatas pada konsep virtual machine.

LLVM digunakan oleh berbagai bahasa pemrograman, seperti:

- C
- C++
- Rust
- Swift
- Julia
- Zig (melalui backend LLVM)
- Kotlin/Native

LLVM memungkinkan pengembang membuat bahasa pemrograman sendiri
tanpa harus menulis seluruh sistem compiler dari awal.

## 1.2 Apa Itu LLVM IR?

LLVM IR atau LLVM Intermediate Representation adalah bahasa
representasi perantara yang digunakan oleh LLVM.

LLVM IR berada di antara bahasa pemrograman tingkat tinggi
dan bahasa mesin.

Contoh kode bahasa C:

```c
int tambah(int a, int b) {
    return a + b;
}
```

Representasi LLVM IR:

```llvm
define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b
    ret i32 %hasil
}
```

LLVM IR memiliki karakteristik:

- Bertipe kuat.
- Menggunakan konsep SSA.
- Mendukung optimasi program.
- Mendukung berbagai arsitektur CPU.
- Memiliki sintaks menyerupai assembly.
- Dapat ditulis secara manual.
- Dapat dihasilkan secara otomatis oleh compiler.

## 1.3 Mengapa Belajar LLVM?

Dengan mempelajari LLVM, kita dapat memahami:

- Cara kerja compiler.
- Cara kerja bahasa pemrograman.
- Representasi data dalam memori.
- Pengelolaan pointer.
- Optimasi kode.
- Pembuatan bahasa pemrograman sendiri.
- Pembuatan compiler.
- Just-In-Time Compilation (JIT).
- Ahead-Of-Time Compilation (AOT).

## 1.4 Bentuk Representasi LLVM

LLVM IR tersedia dalam tiga bentuk utama:

| Representasi | Ekstensi | Keterangan |
|---|---|---|
| Textual IR | `.ll` | Representasi teks yang dapat dibaca manusia |
| Bitcode | `.bc` | Representasi biner LLVM IR |
| In-Memory IR | - | Representasi dalam memori compiler |

Contoh file lainnya yang berhubungan dengan proses kompilasi:

| Ekstensi | Keterangan |
|---|---|
| `.c` | Source code C |
| `.cpp` | Source code C++ |
| `.ll` | LLVM IR |
| `.bc` | LLVM Bitcode |
| `.s` | Assembly |
| `.o` | Object file |
| `.obj` | Object file pada Windows |
| `.exe` | Executable Windows |

---

# 2. Cara Kerja LLVM

Secara umum, proses kompilasi menggunakan LLVM dibagi menjadi
tiga bagian utama:

1. Frontend
2. Middle-end
3. Backend

```text
+--------------------------+
|       Source Code        |
|    C, C++, Rust, dll     |
+------------+-------------+
             |
             v
+--------------------------+
|         Frontend         |
|   Lexer, Parser, AST     |
+------------+-------------+
             |
             v
+--------------------------+
|          LLVM IR         |
+------------+-------------+
             |
             v
+--------------------------+
|        Middle-end        |
|       Optimization       |
+------------+-------------+
             |
             v
+--------------------------+
|          Backend         |
|      Code Generation     |
+------------+-------------+
             |
             v
+--------------------------+
|       Machine Code       |
|    x86, ARM, RISC-V      |
+--------------------------+
```

## 2.1 Frontend

Frontend bertugas membaca source code dan mengubahnya menjadi
representasi perantara.

Contoh tugas frontend:

- Lexical analysis.
- Parsing.
- Semantic analysis.
- Pembuatan Abstract Syntax Tree (AST).
- Pembuatan LLVM IR.

Contoh frontend adalah Clang untuk bahasa C dan C++.

## 2.2 Middle-end

Middle-end bertugas melakukan optimasi LLVM IR.

Contohnya:

- Menghapus kode yang tidak digunakan.
- Menyederhanakan operasi matematika.
- Mengoptimalkan perulangan.
- Mengurangi akses memori yang tidak diperlukan.
- Melakukan function inlining.

## 2.3 Backend

Backend bertugas mengubah LLVM IR menjadi kode untuk
arsitektur tertentu.

Contoh arsitektur:

- x86
- x86-64
- ARM
- AArch64
- RISC-V
- WebAssembly

---

# 3. Instalasi LLVM

## 3.1 Linux Ubuntu/Debian

Perbarui daftar package:

```bash
sudo apt update
```

Install LLVM dan Clang:

```bash
sudo apt install llvm clang lld build-essential
```

Periksa versi:

```bash
llvm-config --version
```

```bash
clang --version
```

```bash
lli --version
```

```bash
llc --version
```

```bash
opt --version
```

Pastikan versi LLVM yang digunakan adalah versi 15 atau lebih baru.

Pada beberapa distribusi Linux, LLVM menggunakan nama perintah
berdasarkan versi.

Contoh:

```bash
llvm-config-18 --version
lli-18 --version
clang-18 --version
opt-18 --version
```

Jika menggunakan perintah dengan nomor versi, sesuaikan seluruh
perintah pada dokumentasi ini.

## 3.2 Arch Linux

```bash
sudo pacman -S llvm clang lld
```

## 3.3 Fedora

```bash
sudo dnf install llvm clang lld
```

## 3.4 macOS

Install menggunakan Homebrew:

```bash
brew install llvm
```

Tambahkan LLVM ke PATH:

```bash
export PATH="$(brew --prefix llvm)/bin:$PATH"
```

Agar permanen pada Zsh:

```bash
echo 'export PATH="$(brew --prefix llvm)/bin:$PATH"' >> ~/.zshrc
```

```bash
source ~/.zshrc
```

## 3.5 Windows

LLVM dapat diunduh melalui:

https://github.com/llvm/llvm-project/releases

Langkah instalasi:

1. Unduh installer LLVM untuk Windows.
2. Jalankan installer.
3. Pilih opsi menambahkan LLVM ke PATH.
4. Selesaikan instalasi.
5. Buka PowerShell.

Periksa instalasi:

```powershell
clang --version
```

```powershell
llvm-as --version
```

Beberapa distribusi LLVM untuk Windows mungkin tidak menyertakan
seluruh utilitas seperti `lli` dan `opt`.

Untuk menghasilkan executable menggunakan Clang, Windows juga
membutuhkan linker, library C, dan Windows SDK yang sesuai.

Alternatif yang direkomendasikan untuk pemula adalah menggunakan
Windows Subsystem for Linux (WSL).

```powershell
wsl --install
```

Kemudian ikuti langkah instalasi Ubuntu di dalam WSL.

## 3.6 Text Editor

Text editor yang dapat digunakan:

- Visual Studio Code
- Neovim
- Vim
- Sublime Text
- Emacs

Untuk Visual Studio Code, cari extension dengan kata kunci:

```text
LLVM IR
```

atau:

```text
LLVM Syntax Highlighting
```

---

# 4. Peralatan LLVM

LLVM menyediakan berbagai command-line tools.

| Perintah | Fungsi |
|---|---|
| `clang` | Compiler C/C++ dan driver kompilasi |
| `lli` | Menjalankan LLVM IR atau bitcode |
| `llvm-as` | Mengubah LLVM IR menjadi bitcode |
| `llvm-dis` | Mengubah bitcode menjadi LLVM IR |
| `llc` | Menghasilkan assembly atau object file |
| `opt` | Melakukan optimasi LLVM IR |
| `llvm-link` | Menggabungkan beberapa modul LLVM |
| `llvm-nm` | Menampilkan simbol |
| `llvm-objdump` | Menampilkan informasi object file |
| `llvm-config` | Menampilkan konfigurasi LLVM |
| `ld.lld` | Linker LLVM untuk platform ELF |

## 4.1 Alur Penggunaan Tools

```text
                 program.ll
                     |
                  llvm-as
                     |
                     v
                 program.bc
                  /      \
                opt      lli
                 |        |
                 v        v
            optimized.bc  Run
                 |
                llc
                 |
                 v
              program.o
                 |
               clang
                 |
                 v
              executable
```

Untuk pembelajaran awal, kita cukup menggunakan:

- `lli`
- `clang`
- `llvm-as`
- `opt`

---

# 5. Program Pertama

Buat folder pembelajaran:

```bash
mkdir belajar-llvm
cd belajar-llvm
```

## 5.1 Program Sederhana

Buat file bernama `main.ll`.

```llvm
define i32 @main() {
entry:
    ret i32 0
}
```

Jalankan:

```bash
lli main.ll
```

Program tersebut tidak menghasilkan tampilan apa pun karena hanya
mengembalikan nilai `0`.

Periksa exit code pada Linux atau macOS:

```bash
echo $?
```

Output:

```text
0
```

Pada PowerShell:

```powershell
$LASTEXITCODE
```

## 5.2 Penjelasan Program

```llvm
define i32 @main()
```

Mendefinisikan fungsi bernama `main` yang mengembalikan integer
32-bit.

```llvm
entry:
```

Merupakan label basic block pertama.

```llvm
ret i32 0
```

Mengembalikan integer bernilai `0`.

## 5.3 Hello World

Buat file `hello.ll`.

```llvm
@message = private constant [14 x i8] c"Hello, World!\00"

declare i32 @puts(ptr)

define i32 @main() {
entry:
    %result = call i32 @puts(ptr @message)
    ret i32 0
}
```

Jalankan:

```bash
lli hello.ll
```

Output:

```text
Hello, World!
```

Alternatif menggunakan Clang:

```bash
clang hello.ll -o hello
./hello
```

## 5.4 Penjelasan Hello World

### Mendefinisikan string

```llvm
@message = private constant [14 x i8] c"Hello, World!\00"
```

Keterangan:

| Bagian | Arti |
|---|---|
| `@message` | Nama variabel global |
| `private` | Simbol hanya digunakan dalam modul |
| `constant` | Data tidak boleh dimodifikasi |
| `[14 x i8]` | Array berisi 14 byte |
| `c"..."` | Literal string LLVM |
| `\00` | Null terminator |

String `Hello, World!` memiliki 13 karakter ASCII ditambah 1 byte
null terminator.

### Mendeklarasikan fungsi eksternal

```llvm
declare i32 @puts(ptr)
```

Fungsi `puts` berasal dari standard library bahasa C.

Fungsi tersebut menerima pointer ke string dan mencetak string
diikuti baris baru.

### Memanggil fungsi

```llvm
%result = call i32 @puts(ptr @message)
```

Instruksi `call` digunakan untuk memanggil fungsi.

---

# 6. Struktur Dasar LLVM IR

Sebuah file LLVM IR dapat memiliki struktur berikut:

```llvm
; Informasi module
source_filename = "main.ll"

; Global variable
@number = global i32 100

; Global constant
@message = private constant [6 x i8] c"Halo!\00"

; External function
declare i32 @puts(ptr)

; Function definition
define i32 @main() {
entry:
    %result = call i32 @puts(ptr @message)
    ret i32 0
}
```

## 6.1 Module

Module merupakan unit representasi LLVM IR yang dapat berisi:

- Global variable.
- Global constant.
- Function declaration.
- Function definition.
- Type definition.
- Metadata.
- Target information.

Satu file `.ll` biasanya merepresentasikan satu module.

## 6.2 Identifier

LLVM IR menggunakan beberapa simbol khusus.

| Simbol | Fungsi | Contoh |
|---|---|---|
| `@` | Global identifier | `@main` |
| `%` | Local identifier atau named type | `%hasil` |
| `;` | Komentar | `; komentar` |
| `!` | Metadata | `!0` |
| `#` | Attribute group | `#0` |
| `:` | Definisi label | `entry:` |

## 6.3 Basic Block

Basic block adalah sekumpulan instruksi yang dijalankan secara
berurutan tanpa percabangan di tengah block.

Contoh:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 20
    %b = mul i32 %a, 2
    ret i32 %b
}
```

Setiap basic block harus diakhiri oleh instruksi terminator.

Contoh terminator:

- `ret`
- `br`
- `switch`
- `unreachable`
- `invoke`

## 6.4 Function Declaration

Deklarasi fungsi tidak memiliki implementasi.

```llvm
declare i32 @puts(ptr)
```

## 6.5 Function Definition

Definisi fungsi memiliki implementasi.

```llvm
define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b
    ret i32 %hasil
}
```

---

# 7. Komentar

Komentar pada LLVM IR menggunakan titik koma (`;`).

```llvm
; Ini adalah komentar

define i32 @main() {
entry:
    ; Menjumlahkan dua angka
    %hasil = add i32 10, 20

    ; Mengembalikan hasil
    ret i32 %hasil
}
```

Komentar juga dapat ditulis setelah instruksi.

```llvm
%hasil = add i32 10, 20 ; Hasilnya adalah 30
```

LLVM IR tidak menyediakan sintaks komentar multiline seperti
`/* ... */` pada bahasa C.

Gunakan beberapa baris komentar:

```llvm
; ==================================
; Nama Program : Belajar LLVM
; Tujuan       : Penjumlahan
; ==================================
```

---

# 8. Tipe Data

LLVM IR merupakan bahasa yang bertipe kuat.

Setiap operasi harus menggunakan tipe data yang sesuai.

## 8.1 Integer

Format integer:

```text
i<jumlah_bit>
```

Contoh:

| Tipe | Ukuran | Penggunaan Umum |
|---|---:|---|
| `i1` | 1 bit | Boolean |
| `i8` | 8 bit | Byte |
| `i16` | 16 bit | Integer pendek |
| `i32` | 32 bit | Integer |
| `i64` | 64 bit | Integer panjang |
| `i128` | 128 bit | Integer besar |

LLVM juga mendukung integer dengan lebar bit lainnya.

Contoh:

```llvm
i3
i7
i24
i256
```

Contoh nilai integer:

```llvm
i8 65
i16 1000
i32 100000
i64 5000000000
```

### Signed dan Unsigned

LLVM tidak membedakan tipe integer signed dan unsigned secara
langsung.

Keduanya menggunakan tipe yang sama, misalnya `i32`.

Perbedaannya ditentukan oleh instruksi yang digunakan.

```llvm
%a = sdiv i32 -10, 2
%b = udiv i32 10, 2
```

Keterangan:

- `sdiv` adalah signed division.
- `udiv` adalah unsigned division.

## 8.2 Floating Point

| Tipe | Ukuran |
|---|---:|
| `half` | 16 bit |
| `bfloat` | 16 bit |
| `float` | 32 bit |
| `double` | 64 bit |
| `fp128` | 128 bit |

Contoh:

```llvm
%a = fadd float 1.5, 2.5
%b = fmul double 2.0, 4.0
```

## 8.3 Boolean

Boolean menggunakan tipe `i1`.

```llvm
i1 true
i1 false
```

Atau:

```llvm
i1 1
i1 0
```

Contoh:

```llvm
%isValid = icmp eq i32 10, 10
```

Hasilnya adalah `i1 true`.

## 8.4 Void

Digunakan pada fungsi yang tidak mengembalikan nilai.

```llvm
define void @proses() {
entry:
    ret void
}
```

## 8.5 Pointer

LLVM modern menggunakan `ptr`.

```llvm
ptr
```

Contoh:

```llvm
%data = alloca i32
```

Variabel `%data` memiliki tipe `ptr`.

## 8.6 Array

```llvm
[5 x i32]
```

Artinya array yang memiliki lima elemen integer 32-bit.

## 8.7 Struct

```llvm
{ i32, double, i8 }
```

## 8.8 Vector

```llvm
<4 x i32>
```

Vector digunakan untuk operasi yang dapat memproses beberapa
elemen sekaligus, termasuk operasi SIMD.

Contoh:

```llvm
%hasil = add <4 x i32>
    <i32 1, i32 2, i32 3, i32 4>,
    <i32 5, i32 6, i32 7, i32 8>
```

Hasil:

```text
[6, 8, 10, 12]
```

## 8.9 Ringkasan Tipe Data

| Bahasa C | LLVM IR yang Umum |
|---|---|
| `char` | `i8` |
| `short` | `i16` |
| `int` | `i32` |
| `long long` | `i64` |
| `float` | `float` |
| `double` | `double` |
| `void` | `void` |
| `int*` | `ptr` |
| `char*` | `ptr` |
| `int[5]` | `[5 x i32]` |

> Pemetaan tipe C dapat berbeda tergantung platform dan ABI.

---

# 9. Variabel dan Konstanta

## 9.1 Local Value

Local value menggunakan simbol `%`.

```llvm
%angka = add i32 10, 20
```

Nilai `%angka` adalah `30`.

Contoh program:

```llvm
define i32 @main() {
entry:
    %a = add i32 5, 5
    %b = add i32 10, 10
    %hasil = add i32 %a, %b

    ret i32 %hasil
}
```

Nilai yang dikembalikan:

```text
30
```

Local value merupakan nilai SSA, bukan variabel mutable seperti
pada bahasa C.

## 9.2 Global Variable

Global variable menggunakan simbol `@`.

```llvm
@umur = global i32 20
```

Contoh penggunaan:

```llvm
@umur = global i32 20

define i32 @main() {
entry:
    %nilai = load i32, ptr @umur
    ret i32 %nilai
}
```

## 9.3 Global Constant

```llvm
@MAX_VALUE = constant i32 100
```

Contoh:

```llvm
@MAX_VALUE = constant i32 100

define i32 @main() {
entry:
    %value = load i32, ptr @MAX_VALUE
    ret i32 %value
}
```

## 9.4 Variabel yang Dapat Diubah

Untuk membuat variabel yang dapat diperbarui, gunakan:

- `alloca`
- `store`
- `load`

```llvm
define i32 @main() {
entry:
    %angka = alloca i32

    store i32 10, ptr %angka
    store i32 20, ptr %angka

    %hasil = load i32, ptr %angka

    ret i32 %hasil
}
```

Nilai terakhir `%hasil` adalah `20`.

## 9.5 Konstanta Langsung

LLVM IR tidak memerlukan deklarasi nilai konstan lokal.

Kita dapat menggunakannya secara langsung.

```llvm
%hasil = mul i32 10, 5
```

Nilai `10` dan `5` merupakan operand konstan.

Sintaks berikut tidak valid:

```llvm
%angka = i32 10
```

Gunakan nilai tersebut langsung pada instruksi yang membutuhkannya.

---

# 10. Operator Aritmatika

## 10.1 Operator Integer

| Instruksi | Fungsi | Operator C |
|---|---|---|
| `add` | Penjumlahan | `+` |
| `sub` | Pengurangan | `-` |
| `mul` | Perkalian | `*` |
| `sdiv` | Pembagian signed | `/` |
| `udiv` | Pembagian unsigned | `/` |
| `srem` | Sisa pembagian signed | `%` |
| `urem` | Sisa pembagian unsigned | `%` |

## 10.2 Penjumlahan

```llvm
%hasil = add i32 10, 5
```

Hasil:

```text
15
```

## 10.3 Pengurangan

```llvm
%hasil = sub i32 10, 5
```

Hasil:

```text
5
```

## 10.4 Perkalian

```llvm
%hasil = mul i32 10, 5
```

Hasil:

```text
50
```

## 10.5 Pembagian

```llvm
%hasil = sdiv i32 10, 5
```

Hasil:

```text
2
```

Pembagian integer membuang bagian pecahan menuju nol.

```llvm
%hasil = sdiv i32 7, 2
```

Hasil:

```text
3
```

## 10.6 Modulo

```llvm
%hasil = srem i32 10, 3
```

Hasil:

```text
1
```

## 10.7 Operasi Matematika Gabungan

Rumus:

```text
(10 + 5) * 2
```

LLVM IR:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 5
    %b = mul i32 %a, 2

    ret i32 %b
}
```

Hasil:

```text
30
```

## 10.8 Floating Point

| Instruksi | Fungsi |
|---|---|
| `fadd` | Penjumlahan |
| `fsub` | Pengurangan |
| `fmul` | Perkalian |
| `fdiv` | Pembagian |
| `frem` | Sisa pembagian |
| `fneg` | Negasi |

Contoh:

```llvm
define double @hitung() {
entry:
    %a = fadd double 10.0, 5.0
    %b = fmul double %a, 2.0
    %c = fdiv double %b, 3.0

    ret double %c
}
```

Hasil:

```text
10.0
```

> Jangan melakukan pembagian integer dengan nol. Operasi tersebut
> menyebabkan undefined behavior pada LLVM IR.

---

# 11. Operator Perbandingan

## 11.1 Integer Comparison

LLVM menggunakan instruksi `icmp` untuk membandingkan integer.

Sintaks:

```text
%hasil = icmp kondisi tipe operand1, operand2
```

Daftar kondisi:

| Kondisi | Keterangan | Operator |
|---|---|---|
| `eq` | Sama dengan | `==` |
| `ne` | Tidak sama dengan | `!=` |
| `sgt` | Signed lebih besar | `>` |
| `sge` | Signed lebih besar atau sama | `>=` |
| `slt` | Signed lebih kecil | `<` |
| `sle` | Signed lebih kecil atau sama | `<=` |
| `ugt` | Unsigned lebih besar | `>` |
| `uge` | Unsigned lebih besar atau sama | `>=` |
| `ult` | Unsigned lebih kecil | `<` |
| `ule` | Unsigned lebih kecil atau sama | `<=` |

Contoh:

```llvm
%a = icmp eq i32 10, 10
%b = icmp ne i32 10, 20
%c = icmp sgt i32 20, 10
%d = icmp slt i32 5, 10
```

Semua perbandingan tersebut menghasilkan `i1 true`.

## 11.2 Floating Point Comparison

Gunakan instruksi `fcmp`.

```llvm
%hasil = fcmp ogt double 10.0, 5.0
```

| Kondisi | Keterangan |
|---|---|
| `oeq` | Ordered equal |
| `one` | Ordered not equal |
| `ogt` | Ordered greater than |
| `oge` | Ordered greater than or equal |
| `olt` | Ordered less than |
| `ole` | Ordered less than or equal |
| `ord` | Kedua operand bukan NaN |
| `uno` | Salah satu operand adalah NaN |

Ordered berarti perbandingan bernilai false jika salah satu
operand merupakan NaN.

## 11.3 Mengubah Hasil Perbandingan Menjadi Integer

```llvm
define i32 @main() {
entry:
    %condition = icmp sgt i32 10, 5
    %result = zext i1 %condition to i32

    ret i32 %result
}
```

Hasil:

```text
1
```

---

# 12. Operator Logika dan Bitwise

## 12.1 Operator Logika

| Instruksi | Fungsi |
|---|---|
| `and` | AND |
| `or` | OR |
| `xor` | Exclusive OR |

Contoh:

```llvm
%a = and i1 true, false
%b = or i1 true, false
%c = xor i1 true, false
```

Hasil:

```text
a = false
b = true
c = true
```

## 12.2 Operator NOT

LLVM IR dapat menggunakan `xor` untuk membuat operasi NOT.

```llvm
%hasil = xor i1 true, true
```

Hasil:

```text
false
```

NOT untuk integer:

```llvm
%hasil = xor i32 10, -1
```

## 12.3 Bitwise AND

```llvm
%hasil = and i32 12, 10
```

Representasi biner:

```text
1100
1010
----
1000
```

Hasil:

```text
8
```

## 12.4 Bitwise OR

```llvm
%hasil = or i32 12, 10
```

Hasil:

```text
14
```

## 12.5 Bitwise XOR

```llvm
%hasil = xor i32 12, 10
```

Hasil:

```text
6
```

## 12.6 Bit Shifting

| Instruksi | Fungsi |
|---|---|
| `shl` | Shift left |
| `lshr` | Logical shift right |
| `ashr` | Arithmetic shift right |

Contoh:

```llvm
%a = shl i32 4, 1
%b = lshr i32 8, 1
%c = ashr i32 -8, 1
```

Hasil:

```text
a = 8
b = 4
c = -4
```

> Instruksi `and` dan `or` pada LLVM bukan operasi short-circuit
> seperti `&&` dan `||` pada bahasa C. Gunakan percabangan jika
> evaluasi operand kedua harus bergantung pada operand pertama.

---

# 13. Manajemen Memori Dasar

LLVM IR menyediakan tiga instruksi utama untuk pengelolaan
memori lokal.

| Instruksi | Fungsi |
|---|---|
| `alloca` | Mengalokasikan memori pada stack |
| `store` | Menyimpan nilai ke memori |
| `load` | Membaca nilai dari memori |

## 13.1 Alloca

```llvm
%angka = alloca i32
```

Instruksi ini menyediakan ruang memori untuk satu nilai `i32`.

Ilustrasi:

```text
%angka
   |
   v
+----------+
|    ?     |
+----------+
```

Memori yang baru dialokasikan belum diinisialisasi.

## 13.2 Store

```llvm
store i32 100, ptr %angka
```

Ilustrasi:

```text
%angka
   |
   v
+----------+
|   100    |
+----------+
```

## 13.3 Load

```llvm
%nilai = load i32, ptr %angka
```

Instruksi tersebut membaca nilai `100` dari memori.

## 13.4 Contoh Program Lengkap

```llvm
define i32 @main() {
entry:
    %angka = alloca i32

    store i32 100, ptr %angka

    %nilai = load i32, ptr %angka

    %hasil = add i32 %nilai, 50

    store i32 %hasil, ptr %angka

    %akhir = load i32, ptr %angka

    ret i32 %akhir
}
```

Nilai yang dikembalikan:

```text
150
```

## 13.5 Alignment

LLVM mendukung penentuan alignment memori.

```llvm
%angka = alloca i32, align 4

store i32 100, ptr %angka, align 4

%nilai = load i32, ptr %angka, align 4
```

`align 4` berarti alamat memori dijamin memiliki alignment
4 byte.

Jangan menentukan alignment yang lebih kuat dari jaminan
alamat memori sebenarnya.

## 13.6 Stack dan Heap

| Stack | Heap |
|---|---|
| Umumnya menggunakan `alloca` | Umumnya menggunakan `malloc` |
| Masa hidup mengikuti fungsi | Masa hidup dikontrol secara manual |
| Dibersihkan ketika fungsi selesai | Perlu dibebaskan menggunakan `free` |
| Cocok untuk data lokal | Cocok untuk data dinamis |

---

# 14. Pointer

Pointer merupakan nilai yang menunjuk ke suatu lokasi memori.

LLVM modern menggunakan opaque pointer dengan tipe `ptr`.

## 14.1 Pointer Dasar

```llvm
define i32 @main() {
entry:
    %pointer = alloca i32

    store i32 42, ptr %pointer

    %value = load i32, ptr %pointer

    ret i32 %value
}
```

Ilustrasi:

```text
%pointer       Memory
   |         +--------+
   +-------->|   42   |
             +--------+
```

## 14.2 Pointer ke Pointer

```llvm
define i32 @main() {
entry:
    %angka = alloca i32
    %pointer = alloca ptr

    store i32 100, ptr %angka

    store ptr %angka, ptr %pointer

    %alamat = load ptr, ptr %pointer

    %nilai = load i32, ptr %alamat

    ret i32 %nilai
}
```

Ilustrasi:

```text
%pointer ---> %angka ---> 100
```

## 14.3 Null Pointer

```llvm
ptr null
```

Contoh pemeriksaan null:

```llvm
%isNull = icmp eq ptr %pointer, null
```

## 14.4 GetElementPtr

Instruksi `getelementptr`, atau sering disingkat GEP,
digunakan untuk menghitung alamat elemen dalam memori.

Contoh:

```llvm
%alamat = getelementptr i32, ptr %data, i32 1
```

Artinya menghitung alamat satu elemen `i32` setelah alamat
dasar `%data`.

GEP tidak membaca isi memori.

Untuk membaca nilainya tetap diperlukan `load`.

```llvm
%nilai = load i32, ptr %alamat
```

Pastikan alamat yang diakses menunjuk ke objek memori yang valid.

## 14.5 Typed Pointer dan Opaque Pointer

Sintaks LLVM lama:

```llvm
%nilai = load i32, i32* %angka
```

Sintaks LLVM modern:

```llvm
%nilai = load i32, ptr %angka
```

Dokumentasi ini menggunakan sintaks kedua.

---

# 15. Percabangan

LLVM IR tidak memiliki keyword `if` dan `else` seperti bahasa
pemrograman tingkat tinggi.

Percabangan dibuat menggunakan instruksi:

- `icmp`
- `fcmp`
- `br`
- `switch`
- `select`

## 15.1 Unconditional Branch

```llvm
br label %selesai
```

Instruksi ini langsung berpindah ke basic block `selesai`.

Contoh:

```llvm
define i32 @main() {
entry:
    br label %selesai

selesai:
    ret i32 0
}
```

## 15.2 Conditional Branch

Sintaks:

```llvm
br i1 %condition, label %benar, label %salah
```

## 15.3 If Else

Kode C:

```c
if (nilai >= 75) {
    return 1;
} else {
    return 0;
}
```

LLVM IR:

```llvm
define i32 @main() {
entry:
    %condition = icmp sge i32 80, 75

    br i1 %condition, label %lulus, label %gagal

lulus:
    ret i32 1

gagal:
    ret i32 0
}
```

## 15.4 If Else dengan Output

```llvm
@msgLulus = private constant [6 x i8] c"Lulus\00"
@msgGagal = private constant [6 x i8] c"Gagal\00"

declare i32 @puts(ptr)

define i32 @main() {
entry:
    %condition = icmp sge i32 80, 75

    br i1 %condition, label %lulus, label %gagal

lulus:
    call i32 @puts(ptr @msgLulus)
    br label %selesai

gagal:
    call i32 @puts(ptr @msgGagal)
    br label %selesai

selesai:
    ret i32 0
}
```

Output:

```text
Lulus
```

## 15.5 Select

Instruksi `select` dapat digunakan untuk memilih salah satu dari
dua nilai.

Dalam C:

```c
int hasil = a > b ? a : b;
```

LLVM IR:

```llvm
define i32 @maksimum(i32 %a, i32 %b) {
entry:
    %condition = icmp sgt i32 %a, %b

    %hasil = select i1 %condition, i32 %a, i32 %b

    ret i32 %hasil
}
```

`select` memilih nilai, bukan memilih basic block yang dijalankan.

## 15.6 Switch Case

Kode C:

```c
switch (angka) {
    case 1:
        return 10;

    case 2:
        return 20;

    default:
        return 0;
}
```

LLVM IR:

```llvm
define i32 @pilih(i32 %angka) {
entry:
    switch i32 %angka, label %default [
        i32 1, label %case1
        i32 2, label %case2
    ]

case1:
    ret i32 10

case2:
    ret i32 20

default:
    ret i32 0
}
```

---

# 16. Perulangan

LLVM IR tidak memiliki instruksi khusus `for` atau `while`.

Perulangan dibuat menggunakan basic block dan instruksi `br`.

## 16.1 Konsep Perulangan

```text
+-------------+
| Inisialisasi|
+------+------+
       |
       v
+-------------+     false
|   Kondisi   |--------------+
+------+------+              |
       | true                |
       v                     |
+-------------+              |
|    Body     |              |
+------+------+              |
       |                     |
       v                     |
+-------------+              |
|  Increment  |              |
+------+------+              |
       |                     |
       +----> Kondisi        |
                             v
                      +-------------+
                      |   Selesai   |
                      +-------------+
```

## 16.2 While Loop

Kode C:

```c
int i = 0;

while (i < 5) {
    printf("%d\n", i);
    i++;
}
```

LLVM IR:

```llvm
@format = private constant [4 x i8] c"%d\0A\00"

declare i32 @printf(ptr, ...)

define i32 @main() {
entry:
    %i = alloca i32

    store i32 0, ptr %i

    br label %condition

condition:
    %current = load i32, ptr %i

    %check = icmp slt i32 %current, 5

    br i1 %check, label %body, label %exit

body:
    call i32 (ptr, ...) @printf(
        ptr @format,
        i32 %current
    )

    %next = add i32 %current, 1

    store i32 %next, ptr %i

    br label %condition

exit:
    ret i32 0
}
```

Output:

```text
0
1
2
3
4
```

## 16.3 Menghitung Jumlah Angka 1 sampai 10

Rumus:

```text
1 + 2 + 3 + ... + 10 = 55
```

LLVM IR:

```llvm
define i32 @main() {
entry:
    %i = alloca i32
    %sum = alloca i32

    store i32 1, ptr %i
    store i32 0, ptr %sum

    br label %condition

condition:
    %current = load i32, ptr %i

    %check = icmp sle i32 %current, 10

    br i1 %check, label %body, label %exit

body:
    %total = load i32, ptr %sum

    %newTotal = add i32 %total, %current

    store i32 %newTotal, ptr %sum

    %next = add i32 %current, 1

    store i32 %next, ptr %i

    br label %condition

exit:
    %hasil = load i32, ptr %sum

    ret i32 %hasil
}
```

Nilai yang dikembalikan:

```text
55
```

## 16.4 Break dan Continue

Konsep `break` dapat dibuat menggunakan:

```llvm
br label %exit
```

Sedangkan `continue` dapat dibuat dengan berpindah ke block
kondisi atau increment.

```llvm
br label %increment
```

Pastikan target percabangan sesuai dengan struktur perulangan.

---

# 17. Fungsi

Fungsi digunakan untuk membagi program menjadi bagian-bagian
yang lebih kecil dan dapat digunakan kembali.

## 17.1 Sintaks Fungsi

```text
define return_type @nama_fungsi(parameter) {
entry:
    instruksi
    ret return_type nilai
}
```

## 17.2 Fungsi Tanpa Parameter

```llvm
define i32 @angka() {
entry:
    ret i32 100
}
```

## 17.3 Fungsi dengan Parameter

```llvm
define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b

    ret i32 %hasil
}
```

## 17.4 Memanggil Fungsi

```llvm
define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b
    ret i32 %hasil
}

define i32 @main() {
entry:
    %result = call i32 @tambah(i32 10, i32 20)

    ret i32 %result
}
```

Hasil:

```text
30
```

## 17.5 Fungsi Void

```llvm
@message = private constant [5 x i8] c"Halo\00"

declare i32 @puts(ptr)

define void @sapa() {
entry:
    call i32 @puts(ptr @message)

    ret void
}

define i32 @main() {
entry:
    call void @sapa()

    ret i32 0
}
```

Output:

```text
Halo
```

## 17.6 Fungsi Rekursif

Contoh menghitung faktorial:

```text
5! = 5 × 4 × 3 × 2 × 1 = 120
```

LLVM IR:

```llvm
define i32 @factorial(i32 %n) {
entry:
    %condition = icmp sle i32 %n, 1

    br i1 %condition, label %base, label %recursive

base:
    ret i32 1

recursive:
    %next = sub i32 %n, 1

    %temp = call i32 @factorial(i32 %next)

    %result = mul i32 %n, %temp

    ret i32 %result
}

define i32 @main() {
entry:
    %hasil = call i32 @factorial(i32 5)

    ret i32 %hasil
}
```

Hasil:

```text
120
```

> Contoh ini ditujukan untuk bilangan nonnegatif kecil.
> Faktorial yang besar dapat melebihi kapasitas `i32`.

---

# 18. Array

Array merupakan kumpulan elemen dengan tipe data yang sama.

## 18.1 Deklarasi Array

```llvm
%angka = alloca [5 x i32]
```

Setara dengan kode C:

```c
int angka[5];
```

## 18.2 Global Array

```llvm
@angka = global [5 x i32] [
    i32 10,
    i32 20,
    i32 30,
    i32 40,
    i32 50
]
```

## 18.3 Mengakses Elemen Array

Untuk mengakses elemen array, gunakan `getelementptr`.

```llvm
@angka = global [5 x i32] [
    i32 10,
    i32 20,
    i32 30,
    i32 40,
    i32 50
]

define i32 @main() {
entry:
    %element = getelementptr [5 x i32],
        ptr @angka,
        i32 0,
        i32 2

    %value = load i32, ptr %element

    ret i32 %value
}
```

Hasil:

```text
30
```

Penjelasan indeks:

```text
Index :  0    1    2    3    4
Data  : 10   20   30   40   50
```

Pada GEP:

- Indeks pertama `0` memilih objek array yang ditunjuk.
- Indeks kedua `2` memilih elemen ketiga.

## 18.4 Mengubah Elemen Array

```llvm
define i32 @main() {
entry:
    %array = alloca [5 x i32]

    %element = getelementptr [5 x i32],
        ptr %array,
        i32 0,
        i32 1

    store i32 100, ptr %element

    %hasil = load i32, ptr %element

    ret i32 %hasil
}
```

Hasil:

```text
100
```

## 18.5 Zero Initializer

Gunakan `zeroinitializer` untuk mengisi seluruh elemen dengan nol.

```llvm
@data = global [10 x i32] zeroinitializer
```

Setara dengan:

```c
int data[10] = {0};
```

## 18.6 Array Multidimensi

Array dua dimensi:

```llvm
%matrix = alloca [3 x [3 x i32]]
```

Setara dengan:

```c
int matrix[3][3];
```

Mengakses `matrix[1][2]`:

```llvm
%element = getelementptr [3 x [3 x i32]],
    ptr %matrix,
    i32 0,
    i32 1,
    i32 2

store i32 50, ptr %element
```

> LLVM IR tidak melakukan pemeriksaan batas array secara otomatis.
> Pastikan indeks selalu berada dalam batas yang valid sebelum
> melakukan `load` atau `store`.

---

# 19. String

LLVM IR tidak memiliki tipe data string khusus seperti bahasa
pemrograman tingkat tinggi.

String sering direpresentasikan sebagai array `i8`.

## 19.1 Deklarasi String

```llvm
@text = private constant [6 x i8] c"Hello\00"
```

Representasi:

```text
+---+---+---+---+---+----+
| H | e | l | l | o | \0 |
+---+---+---+---+---+----+
```

## 19.2 Escape Character

LLVM IR menggunakan escape dua digit hexadecimal untuk
merepresentasikan byte khusus.

| Escape | Keterangan |
|---|---|
| `\00` | Null terminator |
| `\0A` | Newline |
| `\09` | Tab |
| `\0D` | Carriage return |
| `\22` | Tanda kutip ganda |
| `\5C` | Backslash |

Contoh:

```llvm
@text = private constant [7 x i8] c"Hello\0A\00"
```

## 19.3 Menampilkan String

```llvm
@text = private constant [13 x i8] c"Belajar LLVM\00"

declare i32 @puts(ptr)

define i32 @main() {
entry:
    call i32 @puts(ptr @text)

    ret i32 0
}
```

Output:

```text
Belajar LLVM
```

## 19.4 Mengambil Karakter String

```llvm
@text = private constant [6 x i8] c"Hello\00"

define i32 @main() {
entry:
    %alamat = getelementptr [6 x i8],
        ptr @text,
        i32 0,
        i32 1

    %char = load i8, ptr %alamat

    %ascii = zext i8 %char to i32

    ret i32 %ascii
}
```

Karakter indeks pertama adalah `e`.

Nilai ASCII:

```text
101
```

## 19.5 Menghitung Panjang String

Contoh berikut menggunakan fungsi `strlen` dari standard library C
pada platform 64-bit dengan `size_t` bertipe 64-bit.

```llvm
@text = private constant [6 x i8] c"Hello\00"

declare i64 @strlen(ptr)

define i32 @main() {
entry:
    %length = call i64 @strlen(ptr @text)

    %result = trunc i64 %length to i32

    ret i32 %result
}
```

Hasil:

```text
5
```

> Panjang literal string LLVM dihitung berdasarkan jumlah byte,
> bukan jumlah karakter Unicode. Karakter UTF-8 tertentu dapat
> menggunakan lebih dari satu byte.

---

# 20. Struct

Struct digunakan untuk mengelompokkan beberapa data yang dapat
memiliki tipe berbeda.

## 20.1 Deklarasi Struct

Kode C:

```c
struct Person {
    int umur;
    double tinggi;
};
```

LLVM IR:

```llvm
%Person = type {
    i32,
    double
}
```

## 20.2 Membuat Struct

```llvm
%orang = alloca %Person
```

## 20.3 Mengakses Field Struct

```llvm
%Person = type {
    i32,
    double
}

define i32 @main() {
entry:
    %orang = alloca %Person

    %umur = getelementptr %Person,
        ptr %orang,
        i32 0,
        i32 0

    %tinggi = getelementptr %Person,
        ptr %orang,
        i32 0,
        i32 1

    store i32 20, ptr %umur

    store double 170.5, ptr %tinggi

    %hasil = load i32, ptr %umur

    ret i32 %hasil
}
```

Hasil:

```text
20
```

## 20.4 Ilustrasi Struct

```text
Person
+----------------------+
| umur   : i32         |
+----------------------+
| kemungkinan padding  |
+----------------------+
| tinggi : double      |
+----------------------+
```

Compiler dapat menambahkan padding untuk memenuhi kebutuhan
alignment.

## 20.5 Global Struct

```llvm
%Person = type { i32, double }

@budi = global %Person {
    i32 20,
    double 170.5
}
```

## 20.6 ExtractValue

Instruksi `extractvalue` digunakan untuk mengambil nilai dari
aggregate value.

```llvm
%Point = type { i32, i32 }

define i32 @getX() {
entry:
    %x = extractvalue %Point { i32 10, i32 20 }, 0

    ret i32 %x
}
```

## 20.7 InsertValue

Instruksi `insertvalue` menghasilkan aggregate value baru.

```llvm
%Point = type { i32, i32 }

define %Point @buatPoint() {
entry:
    %a = insertvalue %Point zeroinitializer, i32 10, 0

    %b = insertvalue %Point %a, i32 20, 1

    ret %Point %b
}
```

---

# 21. Konversi Tipe Data

LLVM menyediakan berbagai instruksi untuk mengubah tipe data.

| Instruksi | Fungsi |
|---|---|
| `trunc` | Memperkecil ukuran integer |
| `zext` | Memperbesar integer menggunakan zero extension |
| `sext` | Memperbesar integer menggunakan sign extension |
| `fptrunc` | Memperkecil presisi floating point |
| `fpext` | Memperbesar presisi floating point |
| `sitofp` | Signed integer ke floating point |
| `uitofp` | Unsigned integer ke floating point |
| `fptosi` | Floating point ke signed integer |
| `fptoui` | Floating point ke unsigned integer |
| `ptrtoint` | Pointer ke integer |
| `inttoptr` | Integer ke pointer |
| `bitcast` | Menginterpretasikan ulang representasi bit yang kompatibel |

## 21.1 Zero Extension

```llvm
%hasil = zext i8 10 to i32
```

Representasi:

```text
i8  : 00001010
i32 : 00000000 00000000 00000000 00001010
```

## 21.2 Sign Extension

```llvm
%hasil = sext i8 -1 to i32
```

Hasil:

```text
-1
```

## 21.3 Truncation

```llvm
%hasil = trunc i32 300 to i8
```

Hasil bit rendah:

```text
44
```

## 21.4 Integer ke Floating Point

```llvm
%hasil = sitofp i32 10 to double
```

Hasil:

```text
10.0
```

## 21.5 Floating Point ke Integer

```llvm
%hasil = fptosi double 10.75 to i32
```

Hasil:

```text
10
```

## 21.6 Float ke Double

```llvm
%hasil = fpext float 10.5 to double
```

## 21.7 Double ke Float

```llvm
%hasil = fptrunc double 10.5 to float
```

> Konversi dapat menyebabkan kehilangan presisi atau hilangnya
> sebagian bit. Pastikan nilai sesuai dengan rentang tipe tujuan.

---

# 22. Static Single Assignment

## 22.1 Apa Itu SSA?

SSA adalah singkatan dari:

> Static Single Assignment

SSA merupakan bentuk representasi program di mana setiap nama
nilai lokal didefinisikan tepat satu kali secara statis.

Contoh kode C:

```c
int x = 10;
x = x + 5;
x = x * 2;
```

Bentuk SSA:

```text
x1 = 10
x2 = x1 + 5
x3 = x2 * 2
```

LLVM IR:

```llvm
define i32 @main() {
entry:
    %x1 = add i32 0, 10

    %x2 = add i32 %x1, 5

    %x3 = mul i32 %x2, 2

    ret i32 %x3
}
```

Hasil:

```text
30
```

## 22.2 Contoh SSA yang Salah

```llvm
%x = add i32 10, 20
%x = add i32 %x, 5
```

Kode ini salah karena `%x` didefinisikan dua kali.

## 22.3 Contoh SSA yang Benar

```llvm
%x1 = add i32 10, 20
%x2 = add i32 %x1, 5
```

## 22.4 SSA dan Memori

Kode berikut valid:

```llvm
%x = alloca i32

store i32 10, ptr %x

store i32 20, ptr %x
```

Walaupun isi memori berubah, nilai pointer `%x` hanya
didefinisikan satu kali.

SSA membatasi definisi nama nilai, bukan perubahan isi memori.

## 22.5 Keuntungan SSA

SSA memudahkan compiler melakukan:

- Constant propagation.
- Dead code elimination.
- Common subexpression elimination.
- Analisis aliran data.
- Register allocation.
- Optimasi program.

---

# 23. PHI Node

## 23.1 Apa Itu PHI Node?

PHI Node digunakan untuk memilih nilai berdasarkan basic block
asal eksekusi.

PHI Node sangat penting dalam SSA karena variabel tidak boleh
didefinisikan ulang.

Sintaks:

```llvm
%hasil = phi i32 [ %a, %blockA ], [ %b, %blockB ]
```

## 23.2 PHI Node pada Percabangan

Kode C:

```c
int hasil;

if (a > b) {
    hasil = a;
} else {
    hasil = b;
}

return hasil;
```

LLVM IR:

```llvm
define i32 @maksimum(i32 %a, i32 %b) {
entry:
    %condition = icmp sgt i32 %a, %b

    br i1 %condition, label %then, label %else

then:
    br label %merge

else:
    br label %merge

merge:
    %hasil = phi i32 [
        %a, %then
    ], [
        %b, %else
    ]

    ret i32 %hasil
}
```

Ilustrasi:

```text
          entry
         /     \
        v       v
      then     else
        \       /
         v     v
          merge
           phi
```

Jika eksekusi berasal dari `%then`, nilai `%hasil` adalah `%a`.

Jika eksekusi berasal dari `%else`, nilai `%hasil` adalah `%b`.

## 23.3 PHI Node pada Perulangan

Contoh menghitung jumlah angka 1 sampai 10 tanpa `alloca`.

```llvm
define i32 @main() {
entry:
    br label %loop

loop:
    %i = phi i32 [
        1, %entry
    ], [
        %next, %body
    ]

    %sum = phi i32 [
        0, %entry
    ], [
        %newSum, %body
    ]

    %condition = icmp sle i32 %i, 10

    br i1 %condition, label %body, label %exit

body:
    %newSum = add i32 %sum, %i

    %next = add i32 %i, 1

    br label %loop

exit:
    ret i32 %sum
}
```

Hasil:

```text
55
```

## 23.4 Aturan PHI Node

- PHI harus diletakkan di awal basic block.
- PHI harus muncul sebelum instruksi non-PHI.
- PHI harus memiliki incoming value untuk setiap predecessor.
- Semua incoming value harus memiliki tipe yang sama.
- Nilai dipilih berdasarkan predecessor yang membawa eksekusi
  ke block tersebut.

---

# 24. Input dan Output

LLVM IR tidak menyediakan library input dan output tingkat tinggi
secara langsung.

Kita dapat menggunakan fungsi dari standard library C.

## 24.1 Fungsi Input dan Output

| Fungsi | Keterangan |
|---|---|
| `printf` | Menampilkan output terformat |
| `scanf` | Membaca input terformat |
| `puts` | Menampilkan string |
| `putchar` | Menampilkan karakter |
| `getchar` | Membaca karakter |

## 24.2 Print Integer

```llvm
@format = private constant [4 x i8] c"%d\0A\00"

declare i32 @printf(ptr, ...)

define i32 @main() {
entry:
    %angka = add i32 10, 20

    call i32 (ptr, ...) @printf(
        ptr @format,
        i32 %angka
    )

    ret i32 0
}
```

Output:

```text
30
```

## 24.3 Print Floating Point

```llvm
@format = private constant [4 x i8] c"%f\0A\00"

declare i32 @printf(ptr, ...)

define i32 @main() {
entry:
    %nilai = fadd double 10.5, 2.5

    call i32 (ptr, ...) @printf(
        ptr @format,
        double %nilai
    )

    ret i32 0
}
```

Output:

```text
13.000000
```

## 24.4 Print String

```llvm
@format = private constant [4 x i8] c"%s\0A\00"

@nama = private constant [5 x i8] c"Budi\00"

declare i32 @printf(ptr, ...)

define i32 @main() {
entry:
    call i32 (ptr, ...) @printf(
        ptr @format,
        ptr @nama
    )

    ret i32 0
}
```

Output:

```text
Budi
```

## 24.5 Format Specifier

| Format | Tipe Argumen `printf` yang Umum |
|---|---|
| `%d` | `i32` signed |
| `%u` | `i32` unsigned |
| `%lld` | `i64` untuk C `long long` |
| `%f` | `double` |
| `%c` | `i32` |
| `%s` | `ptr` ke string |
| `%p` | `ptr` |
| `%x` | `i32` unsigned hexadecimal |

> Fungsi variadic C seperti `printf` membutuhkan argument
> promotion yang sesuai ABI. Misalnya `float` harus diperbesar
> menjadi `double` sebelum diberikan ke `printf`.

## 24.6 Input Integer Menggunakan Scanf

```llvm
@inputFormat = private constant [3 x i8] c"%d\00"

@outputFormat = private constant [4 x i8] c"%d\0A\00"

declare i32 @scanf(ptr, ...)
declare i32 @printf(ptr, ...)

define i32 @main() {
entry:
    %angka = alloca i32

    %status = call i32 (ptr, ...) @scanf(
        ptr @inputFormat,
        ptr %angka
    )

    %valid = icmp eq i32 %status, 1

    br i1 %valid, label %success, label %error

success:
    %value = load i32, ptr %angka

    call i32 (ptr, ...) @printf(
        ptr @outputFormat,
        i32 %value
    )

    ret i32 0

error:
    ret i32 1
}
```

Input:

```text
100
```

Output:

```text
100
```

Program memeriksa nilai kembalian `scanf` sebelum membaca
isi memori.

---

# 25. Manajemen Memori Dinamis

Untuk menggunakan memori dinamis, kita dapat memanggil fungsi
dari standard library C.

| Fungsi | Keterangan |
|---|---|
| `malloc` | Mengalokasikan memori |
| `calloc` | Mengalokasikan memori dan mengisinya dengan nol |
| `realloc` | Mengubah ukuran alokasi |
| `free` | Membebaskan memori |

Contoh pada bab ini menggunakan platform 64-bit dengan
`size_t` berukuran 64-bit.

## 25.1 Deklarasi Malloc dan Free

```llvm
declare ptr @malloc(i64)

declare void @free(ptr)
```

## 25.2 Mengalokasikan Memori

```llvm
%memory = call ptr @malloc(i64 4)
```

Instruksi tersebut meminta alokasi sebanyak 4 byte.

## 25.3 Contoh Program

```llvm
declare ptr @malloc(i64)
declare void @free(ptr)

define i32 @main() {
entry:
    %memory = call ptr @malloc(i64 4)

    %isNull = icmp eq ptr %memory, null

    br i1 %isNull, label %error, label %success

success:
    store i32 100, ptr %memory

    %value = load i32, ptr %memory

    call void @free(ptr %memory)

    ret i32 %value

error:
    ret i32 1
}
```

Hasil ketika alokasi berhasil:

```text
100
```

## 25.4 Dynamic Array

Contoh mengalokasikan lima integer 32-bit.

```text
5 × 4 byte = 20 byte
```

LLVM IR:

```llvm
declare ptr @malloc(i64)
declare void @free(ptr)

define i32 @main() {
entry:
    %array = call ptr @malloc(i64 20)

    %failed = icmp eq ptr %array, null

    br i1 %failed, label %error, label %success

success:
    %element = getelementptr i32,
        ptr %array,
        i64 2

    store i32 75, ptr %element

    %result = load i32, ptr %element

    call void @free(ptr %array)

    ret i32 %result

error:
    ret i32 1
}
```

Hasil ketika alokasi berhasil:

```text
75
```

## 25.5 Praktik yang Baik

- Periksa apakah hasil alokasi bernilai `null`.
- Inisialisasi memori sebelum membacanya.
- Gunakan `free` setelah selesai menggunakan heap.
- Jangan membaca memori setelah dibebaskan.
- Jangan membebaskan memori yang sama dua kali.
- Jangan memanggil `free` pada memori dari `alloca`.
- Pastikan ukuran alokasi mencukupi.
- Jangan mengembalikan pointer menuju alokasi stack lokal
  setelah fungsi selesai.

---

# 26. Membuat Program Kalkulator

Pada bagian ini kita akan membuat kalkulator sederhana untuk
melakukan penjumlahan dua bilangan integer.

## 26.1 Fitur

- Menerima dua bilangan.
- Menggunakan fungsi penjumlahan.
- Menampilkan hasil.
- Memeriksa keberhasilan input.

## 26.2 Kode Program

Buat file `calculator.ll`.

```llvm
; ==========================================
; Program Kalkulator Sederhana
; ==========================================

@messageA = private constant [18 x i8]
    c"Masukkan angka A:\00"

@messageB = private constant [18 x i8]
    c"Masukkan angka B:\00"

@inputFormat = private constant [3 x i8]
    c"%d\00"

@outputFormat = private constant [11 x i8]
    c"Hasil: %d\0A\00"

@errorMessage = private constant [18 x i8]
    c"Input tidak valid\00"

; External functions

declare i32 @puts(ptr)

declare i32 @printf(ptr, ...)

declare i32 @scanf(ptr, ...)

; Fungsi penjumlahan

define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b

    ret i32 %hasil
}

; Fungsi utama

define i32 @main() {
entry:
    %angkaA = alloca i32
    %angkaB = alloca i32

    ; Input angka pertama

    call i32 @puts(ptr @messageA)

    %statusA = call i32 (ptr, ...) @scanf(
        ptr @inputFormat,
        ptr %angkaA
    )

    %validA = icmp eq i32 %statusA, 1

    br i1 %validA, label %inputB, label %error

inputB:
    ; Input angka kedua

    call i32 @puts(ptr @messageB)

    %statusB = call i32 (ptr, ...) @scanf(
        ptr @inputFormat,
        ptr %angkaB
    )

    %validB = icmp eq i32 %statusB, 1

    br i1 %validB, label %calculate, label %error

calculate:
    ; Membaca nilai dari memori

    %a = load i32, ptr %angkaA
    %b = load i32, ptr %angkaB

    ; Memanggil fungsi tambah

    %hasil = call i32 @tambah(
        i32 %a,
        i32 %b
    )

    ; Menampilkan hasil

    call i32 (ptr, ...) @printf(
        ptr @outputFormat,
        i32 %hasil
    )

    ret i32 0

error:
    call i32 @puts(ptr @errorMessage)

    ret i32 1
}
```

## 26.3 Menjalankan Program

```bash
lli calculator.ll
```

Atau:

```bash
clang calculator.ll -o calculator
```

```bash
./calculator
```

## 26.4 Contoh Output

```text
Masukkan angka A:
10
Masukkan angka B:
20
Hasil: 30
```

Jika input tidak valid:

```text
Masukkan angka A:
abc
Input tidak valid
```

## 26.5 Alur Program

```text
START
  |
  v
Input A
  |
  v
Valid? ---- Tidak ----> Error
  |
  Ya
  |
  v
Input B
  |
  v
Valid? ---- Tidak ----> Error
  |
  Ya
  |
  v
Panggil fungsi tambah
  |
  v
Tampilkan hasil
  |
  v
END
```

## 26.6 Pengembangan Selanjutnya

Tambahkan fungsi:

```llvm
define i32 @kurang(i32 %a, i32 %b) {
entry:
    %hasil = sub i32 %a, %b

    ret i32 %hasil
}
```

```llvm
define i32 @kali(i32 %a, i32 %b) {
entry:
    %hasil = mul i32 %a, %b

    ret i32 %hasil
}
```

Untuk pembagian signed, pastikan pembagi bukan nol dan hindari
kasus `-2147483648 / -1` pada `i32`.

Kalkulator sederhana ini belum menangani seluruh kondisi overflow
dan input di luar rentang integer.

---

# 27. Kompilasi dan Eksekusi

## 27.1 Menjalankan LLVM IR Secara Langsung

```bash
lli main.ll
```

## 27.2 Mengubah LLVM IR Menjadi Bitcode

```bash
llvm-as main.ll -o main.bc
```

Hasil:

```text
main.bc
```

## 27.3 Menjalankan Bitcode

```bash
lli main.bc
```

## 27.4 Mengubah Bitcode Menjadi LLVM IR

```bash
llvm-dis main.bc -o output.ll
```

## 27.5 Menghasilkan Assembly

```bash
llc main.ll -o main.s
```

## 27.6 Menghasilkan Object File

```bash
llc -filetype=obj main.ll -o main.o
```

## 27.7 Menghasilkan Executable

Cara paling sederhana:

```bash
clang main.ll -o program
```

Menjalankan program:

```bash
./program
```

Pada Windows:

```powershell
clang main.ll -o program.exe
```

```powershell
.\program.exe
```

## 27.8 Melakukan Linking Object File

Pada Linux dengan target yang mendukung PIC:

```bash
llc -relocation-model=pic -filetype=obj main.ll -o main.o
```

```bash
clang main.o -o program
```

```bash
./program
```

## 27.9 Menggabungkan Beberapa LLVM Module

File `math.ll`:

```llvm
define i32 @tambah(i32 %a, i32 %b) {
entry:
    %hasil = add i32 %a, %b

    ret i32 %hasil
}
```

File `main.ll`:

```llvm
declare i32 @tambah(i32, i32)

define i32 @main() {
entry:
    %hasil = call i32 @tambah(
        i32 10,
        i32 20
    )

    ret i32 %hasil
}
```

Gabungkan:

```bash
llvm-link main.ll math.ll -o program.bc
```

Jalankan:

```bash
lli program.bc
```

Atau langsung menggunakan Clang:

```bash
clang main.ll math.ll -o program
```

## 27.10 Validasi LLVM IR

Gunakan `llvm-as` untuk memeriksa sintaks dan validitas dasar IR.

```bash
llvm-as main.ll -o main.bc
```

Gunakan verifier LLVM:

```bash
opt -passes=verify -disable-output main.ll
```

Jika tidak terdapat pesan error, IR lolos pemeriksaan verifier.

> Verifier tidak menjamin bahwa program bebas dari kesalahan
> logika, akses memori tidak valid, atau undefined behavior.

## 27.11 Exit Code dan Output

Instruksi berikut:

```llvm
ret i32 100
```

Tidak mencetak angka `100` ke terminal.

Instruksi tersebut mengembalikan nilai sebagai exit code fungsi
`main`.

Untuk menampilkan angka ke terminal, gunakan `printf`.

Pada sistem Unix, exit status yang tersedia melalui shell
umumnya hanya mencakup 8 bit terendah.

---

# 28. Optimasi Program

Salah satu keunggulan LLVM adalah kemampuan melakukan optimasi IR.

## 28.1 Level Optimasi

| Level | Keterangan |
|---|---|
| `O0` | Tanpa optimasi utama |
| `O1` | Optimasi dasar |
| `O2` | Optimasi umum |
| `O3` | Optimasi lebih agresif |
| `Os` | Optimasi ukuran program |
| `Oz` | Optimasi ukuran yang lebih agresif |

## 28.2 Optimasi Menggunakan Clang

```bash
clang -O2 main.ll -o program
```

```bash
clang -O3 main.ll -o program
```

## 28.3 Optimasi Menggunakan Opt

```bash
opt -S -passes="default<O2>" main.ll -o optimized.ll
```

Keterangan:

- `-S` menghasilkan textual LLVM IR.
- `-passes` menentukan pipeline optimasi.
- `default<O2>` menggunakan pipeline optimasi O2.

## 28.4 Constant Folding

Sebelum optimasi:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 20

    %b = mul i32 %a, 2

    ret i32 %b
}
```

Setelah optimasi, bentuk sederhananya dapat menjadi:

```llvm
define i32 @main() {
entry:
    ret i32 60
}
```

Compiler menghitung operasi konstan saat proses kompilasi.

## 28.5 Dead Code Elimination

Sebelum:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 20

    %b = mul i32 20, 30

    ret i32 %a
}
```

Variabel `%b` tidak digunakan dan operasinya tidak memiliki
efek samping sehingga dapat dihapus.

Setelah optimasi:

```llvm
define i32 @main() {
entry:
    ret i32 30
}
```

## 28.6 Mem2Reg

`mem2reg` atau memory to register digunakan untuk mempromosikan
alokasi stack yang memenuhi syarat menjadi SSA value.

Sebelum:

```llvm
define i32 @main() {
entry:
    %x = alloca i32

    store i32 10, ptr %x

    %nilai = load i32, ptr %x

    ret i32 %nilai
}
```

Jalankan:

```bash
opt -S -passes=mem2reg main.ll -o optimized.ll
```

Hasil sederhananya dapat menjadi:

```llvm
define i32 @main() {
entry:
    ret i32 10
}
```

## 28.7 Beberapa Optimization Pass

| Pass | Fungsi |
|---|---|
| `mem2reg` | Mempromosikan variabel stack menjadi SSA |
| `instcombine` | Menyederhanakan instruksi |
| `simplifycfg` | Menyederhanakan control flow graph |
| `dce` | Menghapus dead code |
| `adce` | Aggressive dead code elimination |
| `sroa` | Scalar replacement of aggregates |
| `gvn` | Global value numbering |
| `licm` | Loop invariant code motion |

Contoh penggunaan beberapa pass:

```bash
opt -S -passes="mem2reg,instcombine,simplifycfg" \
    main.ll -o optimized.ll
```

Melihat daftar pass yang tersedia:

```bash
opt --print-passes
```

Hasil optimasi dapat berbeda tergantung versi LLVM dan target.

---

# 29. Mengubah Bahasa C Menjadi LLVM IR

Salah satu cara terbaik mempelajari LLVM IR adalah dengan
menulis program C kemudian melihat IR yang dihasilkan Clang.

## 29.1 Membuat Program C

Buat file `main.c`.

```c
#include <stdio.h>

int tambah(int a, int b) {
    return a + b;
}

int main(void) {
    int hasil = tambah(10, 20);

    printf("%d\n", hasil);

    return 0;
}
```

## 29.2 Menghasilkan LLVM IR

```bash
clang -S -emit-llvm main.c -o main.ll
```

Lihat hasilnya:

```bash
cat main.ll
```

## 29.3 Menghasilkan LLVM Bitcode

```bash
clang -c -emit-llvm main.c -o main.bc
```

Jalankan:

```bash
lli main.bc
```

## 29.4 Menghasilkan LLVM IR Tanpa Optimasi

```bash
clang -O0 -S -emit-llvm main.c -o main_O0.ll
```

## 29.5 Menghasilkan LLVM IR dengan Optimasi

```bash
clang -O2 -S -emit-llvm main.c -o main_O2.ll
```

## 29.6 Membandingkan Hasil Optimasi

Pada Linux atau macOS:

```bash
diff -u main_O0.ll main_O2.ll
```

Perhatikan perbedaan:

- Jumlah instruksi.
- Penggunaan `alloca`.
- Penggunaan `load`.
- Penggunaan `store`.
- Pemanggilan fungsi.
- Penggunaan nilai konstan.

## 29.7 Menghasilkan IR yang Mudah Dioptimasi Manual

Clang pada level `-O0` biasanya menambahkan atribut `optnone`.

Untuk eksperimen menggunakan `opt`, atribut tersebut dapat
dinonaktifkan ketika menghasilkan IR.

```bash
clang -O0 \
    -Xclang -disable-O0-optnone \
    -fno-discard-value-names \
    -S -emit-llvm main.c \
    -o main.ll
```

Kemudian jalankan:

```bash
opt -S -passes=mem2reg main.ll -o optimized.ll
```

Cara ini membantu mempelajari perubahan variabel lokal menjadi SSA.

---

# 30. Kesalahan Umum

## 30.1 Mendefinisikan Variabel Lokal Dua Kali

Salah:

```llvm
%x = add i32 10, 20
%x = add i32 %x, 5
```

Benar:

```llvm
%x1 = add i32 10, 20
%x2 = add i32 %x1, 5
```

## 30.2 Tipe Data Tidak Sama

Salah:

```llvm
%hasil = add i32 10, i64 20
```

Benar:

```llvm
%hasil = add i32 10, 20
```

Jika operand memang bertipe berbeda, lakukan konversi terlebih dahulu.

## 30.3 Basic Block Tidak Memiliki Terminator

Salah:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 20
}
```

Benar:

```llvm
define i32 @main() {
entry:
    %a = add i32 10, 20

    ret i32 %a
}
```

## 30.4 Ukuran String Salah

Salah:

```llvm
@text = constant [5 x i8] c"Hello\00"
```

Benar:

```llvm
@text = constant [6 x i8] c"Hello\00"
```

String `Hello` membutuhkan 5 byte ditambah 1 null terminator.

## 30.5 Menggunakan Pointer Sebagai Integer

Salah:

```llvm
%angka = alloca i32

%hasil = add i32 %angka, 10
```

Benar:

```llvm
%angka = alloca i32

store i32 20, ptr %angka

%nilai = load i32, ptr %angka

%hasil = add i32 %nilai, 10
```

## 30.6 Membaca Memori yang Belum Diinisialisasi

Tidak aman:

```llvm
%angka = alloca i32

%nilai = load i32, ptr %angka
```

Lebih baik:

```llvm
%angka = alloca i32

store i32 0, ptr %angka

%nilai = load i32, ptr %angka
```

## 30.7 Menggunakan Tipe Kondisi yang Salah

Salah:

```llvm
br i32 1, label %yes, label %no
```

Benar:

```llvm
br i1 true, label %yes, label %no
```

## 30.8 Menggunakan Sintaks Pointer Lama

Sintaks lama:

```llvm
%nilai = load i32, i32* %angka
```

Sintaks modern:

```llvm
%nilai = load i32, ptr %angka
```

## 30.9 Function Tidak Dideklarasikan

Jika memanggil fungsi eksternal seperti `printf`, pastikan
fungsi tersebut dideklarasikan.

```llvm
declare i32 @printf(ptr, ...)
```

## 30.10 Menggunakan Instruksi Setelah Terminator

Salah:

```llvm
entry:
    ret i32 0

    %hasil = add i32 10, 20
```

Benar:

```llvm
entry:
    %hasil = add i32 10, 20

    ret i32 %hasil
```

## 30.11 LLVM Tool Berbeda Versi

Periksa versi seluruh tools:

```bash
clang --version
llvm-as --version
lli --version
opt --version
llc --version
```

Sebaiknya gunakan tools dari versi mayor LLVM yang sama untuk
mengurangi masalah kompatibilitas IR dan bitcode.

---

# 31. Struktur Project

Contoh struktur project pembelajaran LLVM:

```text
belajar-llvm/
│
├── README.md
├── Makefile
├── .gitignore
│
├── docs/
│   └── belajar-llvm-untuk-pemula.md
│
├── src/
│   ├── main.ll
│   └── math.ll
│
├── examples/
│   ├── 01-hello-world.ll
│   ├── 02-variable.ll
│   ├── 03-arithmetic.ll
│   ├── 04-comparison.ll
│   ├── 05-condition.ll
│   ├── 06-loop.ll
│   ├── 07-function.ll
│   ├── 08-array.ll
│   ├── 09-pointer.ll
│   ├── 10-struct.ll
│   ├── 11-phi.ll
│   └── 12-calculator.ll
│
└── build/
```

## 31.1 Makefile

Contoh Makefile sederhana untuk Linux dan macOS.

```makefile
CLANG = clang
LLVM_AS = llvm-as
LLVM_LINK = llvm-link
LLI = lli
OPT = opt

SRC = $(wildcard src/*.ll)

BUILD = build

TARGET = $(BUILD)/program

.PHONY: all run bitcode optimize verify clean

all: $(TARGET)

$(BUILD):
	mkdir -p $(BUILD)

$(TARGET): $(SRC) | $(BUILD)
	$(CLANG) $(SRC) -o $(TARGET)

run: $(TARGET)
	./$(TARGET)

bitcode: | $(BUILD)
	$(LLVM_LINK) $(SRC) -o $(BUILD)/program.bc

optimize: bitcode
	$(OPT) -S -passes="default<O2>" \
		$(BUILD)/program.bc \
		-o $(BUILD)/optimized.ll

verify: bitcode
	$(OPT) -passes=verify -disable-output \
		$(BUILD)/program.bc

clean:
	rm -rf $(BUILD)
```

> Makefile menggunakan karakter TAB pada awal setiap perintah,
> bukan spasi biasa.

## 31.2 Menjalankan Makefile

Kompilasi:

```bash
make
```

Menjalankan program:

```bash
make run
```

Menghasilkan bitcode:

```bash
make bitcode
```

Optimasi:

```bash
make optimize
```

Validasi:

```bash
make verify
```

Membersihkan hasil build:

```bash
make clean
```

## 31.3 Gitignore

Buat file `.gitignore`.

```gitignore
# Build directory
build/

# LLVM Bitcode
*.bc

# Object files
*.o
*.obj

# Executable
*.exe
*.out

# Assembly generated files
*.s

# Editor temporary files
*.swp
*~

# Operating system
.DS_Store
Thumbs.db
```

---

# 32. Latihan

## 32.1 Tingkat Dasar

### Latihan 1 — Hello LLVM

Buat program yang menampilkan:

```text
Saya sedang belajar LLVM!
```

Materi:

- Global constant.
- String.
- `puts`.
- `main`.

### Latihan 2 — Penjumlahan

Buat program untuk menghitung:

```text
100 + 50
```

Output:

```text
150
```

### Latihan 3 — Operasi Aritmatika

Hitung:

```text
(20 + 10) * 3 - 5
```

Output:

```text
85
```

### Latihan 4 — Luas Persegi Panjang

Diketahui:

```text
Panjang = 10
Lebar   = 5
```

Rumus:

```text
Luas = Panjang × Lebar
```

Output:

```text
50
```

### Latihan 5 — Ganjil atau Genap

Buat program yang menentukan apakah sebuah bilangan merupakan
bilangan ganjil atau genap.

Gunakan:

- `srem`
- `icmp`
- `br`
- `puts`

## 32.2 Tingkat Menengah

### Latihan 6 — Nilai Terbesar

Buat fungsi:

```llvm
define i32 @max(i32 %a, i32 %b)
```

Fungsi mengembalikan angka terbesar antara dua parameter.

### Latihan 7 — Perulangan

Tampilkan angka:

```text
1
2
3
4
5
6
7
8
9
10
```

### Latihan 8 — Faktorial

Hitung:

```text
6! = 720
```

Gunakan fungsi rekursif dan tampilkan hasil dengan `printf`.

### Latihan 9 — Array

Buat array:

```text
[10, 20, 30, 40, 50]
```

Hitung jumlah seluruh elemen.

Output:

```text
150
```

### Latihan 10 — Rata-Rata

Hitung rata-rata:

```text
80, 90, 70, 100, 85
```

Output:

```text
85
```

## 32.3 Tingkat Lanjutan

### Latihan 11 — Fibonacci

Buat program yang menghasilkan:

```text
0 1 1 2 3 5 8 13 21 34
```

### Latihan 12 — Kalkulator Lengkap

Tambahkan operasi:

- Penjumlahan.
- Pengurangan.
- Perkalian.
- Pembagian.
- Modulo.

Gunakan instruksi `switch` untuk memilih operasi.

### Latihan 13 — PHI Node

Buat perulangan tanpa menggunakan:

- `alloca`
- `store`
- `load`

Gunakan PHI Node untuk mengelola nilai perulangan.

### Latihan 14 — Struct Mahasiswa

Buat struct yang menyimpan:

```text
NIM
Umur
Nilai
```

Kemudian tampilkan isi struct tersebut.

### Latihan 15 — Mini Compiler

Buat program menggunakan bahasa pemrograman yang dikuasai
untuk menerjemahkan ekspresi:

```text
10 + 20
```

Menjadi LLVM IR:

```llvm
define i32 @main() {
entry:
    %hasil = add i32 10, 20

    ret i32 %hasil
}
```

Kembangkan agar mendukung operasi matematika lainnya.

---

# 33. Cheat Sheet

## 33.1 Program Dasar

```llvm
define i32 @main() {
entry:
    ret i32 0
}
```

## 33.2 Global Variable

```llvm
@angka = global i32 100
```

## 33.3 Global Constant

```llvm
@MAX = constant i32 100
```

## 33.4 String

```llvm
@text = private constant [6 x i8] c"Hello\00"
```

## 33.5 Variabel Lokal

```llvm
%x = alloca i32
store i32 10, ptr %x
%value = load i32, ptr %x
```

## 33.6 Aritmatika

```llvm
%a = add i32 10, 5
%b = sub i32 10, 5
%c = mul i32 10, 5
%d = sdiv i32 10, 5
%e = srem i32 10, 5
```

## 33.7 Floating Point

```llvm
%a = fadd double 10.0, 5.0
%b = fsub double 10.0, 5.0
%c = fmul double 10.0, 5.0
%d = fdiv double 10.0, 5.0
```

## 33.8 Perbandingan

```llvm
%a = icmp eq i32 10, 20
%b = icmp ne i32 10, 20
%c = icmp sgt i32 10, 20
%d = icmp slt i32 10, 20
%e = icmp sge i32 10, 20
%f = icmp sle i32 10, 20
```

## 33.9 Logika

```llvm
%a = and i1 true, false
%b = or i1 true, false
%c = xor i1 true, false
```

## 33.10 Percabangan

```llvm
%condition = icmp sgt i32 10, 5

br i1 %condition, label %yes, label %no
```

## 33.11 Unconditional Branch

```llvm
br label %next
```

## 33.12 Fungsi

```llvm
define i32 @add(i32 %a, i32 %b) {
entry:
    %result = add i32 %a, %b

    ret i32 %result
}
```

## 33.13 Memanggil Fungsi

```llvm
%result = call i32 @add(i32 10, i32 20)
```

## 33.14 Print String

```llvm
declare i32 @puts(ptr)
```

```llvm
call i32 @puts(ptr @text)
```

## 33.15 Print Integer

```llvm
@fmt = private constant [4 x i8] c"%d\0A\00"

declare i32 @printf(ptr, ...)
```

```llvm
call i32 (ptr, ...) @printf(ptr @fmt, i32 100)
```

## 33.16 Array

```llvm
%array = alloca [10 x i32]
```

## 33.17 Akses Array

```llvm
%element = getelementptr [10 x i32],
    ptr %array,
    i32 0,
    i32 2
```

## 33.18 Pointer

```llvm
%pointer = alloca i32
```

## 33.19 Null Pointer

```llvm
%isNull = icmp eq ptr %pointer, null
```

## 33.20 Struct

```llvm
%Person = type { i32, double }
```

## 33.21 Konversi Tipe

```llvm
%a = zext i8 10 to i32
%b = sext i8 -1 to i32
%c = trunc i32 100 to i8
%d = sitofp i32 10 to double
%e = fptosi double 10.5 to i32
```

## 33.22 PHI Node

```llvm
%value = phi i32 [ 10, %left ], [ 20, %right ]
```

## 33.23 Select

```llvm
%result = select i1 %condition, i32 1, i32 0
```

## 33.24 Perintah Terminal

| Tujuan | Perintah |
|---|---|
| Menjalankan IR | `lli main.ll` |
| Membuat bitcode | `llvm-as main.ll -o main.bc` |
| Membaca bitcode | `llvm-dis main.bc -o main.ll` |
| Membuat assembly | `llc main.ll -o main.s` |
| Membuat executable | `clang main.ll -o main` |
| Menjalankan executable | `./main` |
| Optimasi IR | `opt -S -passes="default<O2>" main.ll -o opt.ll` |
| Validasi IR | `opt -passes=verify -disable-output main.ll` |
| C ke LLVM IR | `clang -S -emit-llvm main.c -o main.ll` |
| C ke bitcode | `clang -c -emit-llvm main.c -o main.bc` |
| Informasi versi | `llvm-config --version` |

---

# 34. Roadmap Pembelajaran

## Tahap 1 — Dasar Pemrograman

- [ ] Memahami bilangan biner.
- [ ] Memahami hexadecimal.
- [ ] Memahami tipe data.
- [ ] Memahami variabel.
- [ ] Memahami operator matematika.
- [ ] Memahami percabangan.
- [ ] Memahami perulangan.
- [ ] Memahami fungsi.

## Tahap 2 — Dasar LLVM IR

- [ ] Instalasi LLVM.
- [ ] Menggunakan Clang.
- [ ] Menggunakan LLI.
- [ ] Membuat Hello World.
- [ ] Memahami module.
- [ ] Memahami basic block.
- [ ] Memahami instruksi.
- [ ] Memahami terminator.
- [ ] Memahami global dan local identifier.

## Tahap 3 — Memori

- [ ] Memahami stack.
- [ ] Memahami heap.
- [ ] Menggunakan alloca.
- [ ] Menggunakan store.
- [ ] Menggunakan load.
- [ ] Memahami pointer.
- [ ] Memahami GEP.
- [ ] Menggunakan array.
- [ ] Menggunakan struct.
- [ ] Menggunakan malloc dan free.

## Tahap 4 — Control Flow

- [ ] Menggunakan icmp.
- [ ] Menggunakan fcmp.
- [ ] Membuat if else.
- [ ] Membuat switch case.
- [ ] Membuat while loop.
- [ ] Membuat for loop.
- [ ] Membuat fungsi rekursif.
- [ ] Memahami Control Flow Graph.

## Tahap 5 — SSA dan Optimasi

- [ ] Memahami SSA.
- [ ] Memahami PHI Node.
- [ ] Memahami dominance.
- [ ] Memahami use-def chain.
- [ ] Memahami mem2reg.
- [ ] Mempelajari optimization pass.
- [ ] Mempelajari constant folding.
- [ ] Mempelajari dead code elimination.

## Tahap 6 — LLVM API

Setelah memahami LLVM IR, lanjutkan dengan LLVM API.

Pilihan bahasa:

| Bahasa | Library atau API |
|---|---|
| C++ | LLVM C++ API |
| C | LLVM C API |
| Rust | Inkwell atau llvm-sys |
| Python | llvmlite |
| Go | tinygo.org/x/go-llvm |

Materi:

- [ ] LLVMContext.
- [ ] Module.
- [ ] IRBuilder.
- [ ] Function.
- [ ] BasicBlock.
- [ ] Value.
- [ ] Type.
- [ ] TargetMachine.
- [ ] Verifier.

## Tahap 7 — Membuat Compiler Sendiri

Pelajari komponen berikut:

- [ ] Token.
- [ ] Lexer.
- [ ] Parser.
- [ ] Abstract Syntax Tree.
- [ ] Symbol table.
- [ ] Type system.
- [ ] Semantic analysis.
- [ ] Code generation.
- [ ] LLVM IR generation.
- [ ] Optimization.
- [ ] Linking.
- [ ] Runtime library.

Arsitektur compiler sederhana:

```text
Source Code
     |
     v
   Lexer
     |
     v
   Tokens
     |
     v
   Parser
     |
     v
    AST
     |
     v
Semantic Analysis
     |
     v
LLVM IR Generator
     |
     v
  LLVM IR
     |
     v
 Optimization
     |
     v
 Code Generation
     |
     v
 Object File
     |
     v
   Linker
     |
     v
 Executable
```

## Tahap 8 — Materi Lanjutan

- [ ] Just-In-Time Compilation.
- [ ] Ahead-Of-Time Compilation.
- [ ] LLVM ORC JIT.
- [ ] LLVM Pass Manager.
- [ ] Custom Optimization Pass.
- [ ] Machine IR.
- [ ] Instruction Selection.
- [ ] Register Allocation.
- [ ] Debug Information.
- [ ] DWARF.
- [ ] Target Triple.
- [ ] Data Layout.
- [ ] Calling Convention.
- [ ] Application Binary Interface (ABI).
- [ ] MLIR.

## Rekomendasi Jadwal Belajar 30 Hari

| Hari | Materi |
|---|---|
| 1–2 | Pengenalan dan instalasi LLVM |
| 3–4 | Hello World dan sintaks dasar |
| 5–6 | Tipe data dan variabel |
| 7–8 | Operator aritmatika |
| 9–10 | Perbandingan dan logika |
| 11–12 | Memori dan pointer |
| 13–14 | Percabangan |
| 15–16 | Perulangan |
| 17–18 | Fungsi dan rekursi |
| 19–20 | Array dan string |
| 21–22 | Struct dan konversi tipe |
| 23–24 | SSA dan PHI Node |
| 25–26 | Input, output, dan heap |
| 27 | Kompilasi dan linking |
| 28 | Optimasi LLVM IR |
| 29 | Membuat kalkulator |
| 30 | Eksperimen mini compiler |

---

# 35. Referensi

## 35.1 Dokumentasi Resmi LLVM

### LLVM Homepage

https://llvm.org/

### LLVM Documentation

https://llvm.org/docs/

### LLVM Language Reference Manual

https://llvm.org/docs/LangRef.html

Referensi utama untuk mempelajari:

- Sintaks LLVM IR.
- Instruksi.
- Tipe data.
- Function attributes.
- Metadata.
- Aturan semantik LLVM IR.

### LLVM Programmer's Manual

https://llvm.org/docs/ProgrammersManual.html

### LLVM Command Guide

https://llvm.org/docs/CommandGuide/

### LLVM Getting Started

https://llvm.org/docs/GettingStarted.html

### LLVM Optimization Passes

https://llvm.org/docs/Passes.html

### LLVM GetElementPtr

https://llvm.org/docs/GetElementPtr.html

### LLVM Opaque Pointers

https://llvm.org/docs/OpaquePointers.html

### LLVM Undefined Behavior

https://llvm.org/docs/UndefinedBehavior.html

## 35.2 Tutorial Pembuatan Compiler

### My First Language Frontend with LLVM

https://llvm.org/docs/tutorial/MyFirstLanguageFrontend/

Tutorial resmi pembuatan bahasa pemrograman Kaleidoscope.

Materi yang dipelajari:

- Lexer.
- Parser.
- AST.
- LLVM IR generation.
- JIT compilation.
- Control flow.
- Mutable variables.
- Object file generation.

## 35.3 Clang Documentation

https://clang.llvm.org/docs/

## 35.4 LLVM GitHub Repository

https://github.com/llvm/llvm-project

## 35.5 Compiler Explorer

https://godbolt.org/

Compiler Explorer dapat digunakan untuk mempelajari hasil
kompilasi bahasa C, C++, Rust, dan bahasa lainnya.

Gunakan compiler Clang dengan opsi:

```text
-S -emit-llvm
```

## 35.6 llvmlite

https://llvmlite.readthedocs.io/

Library Python untuk menghasilkan dan memanipulasi LLVM IR.

## 35.7 Inkwell

https://github.com/TheDan64/inkwell

Library Rust untuk menggunakan LLVM API.

---

# Glosarium

| Istilah | Pengertian |
|---|---|
| LLVM | Infrastruktur compiler modular |
| IR | Intermediate Representation |
| SSA | Static Single Assignment |
| AST | Abstract Syntax Tree |
| CFG | Control Flow Graph |
| GEP | GetElementPtr |
| ABI | Application Binary Interface |
| JIT | Just-In-Time Compilation |
| AOT | Ahead-Of-Time Compilation |
| CPU | Central Processing Unit |
| SIMD | Single Instruction Multiple Data |
| Module | Unit representasi LLVM IR |
| Basic Block | Kumpulan instruksi dengan satu terminator |
| Terminator | Instruksi terakhir pada basic block |
| Operand | Nilai yang digunakan suatu instruksi |
| Opcode | Jenis operasi instruksi |
| Pointer | Nilai yang menunjuk lokasi memori |
| Stack | Area memori untuk data lokal dan pemanggilan fungsi |
| Heap | Area memori untuk alokasi dinamis |
| Bitcode | Representasi biner LLVM IR |
| Assembly | Representasi tekstual instruksi mesin |
| Machine Code | Instruksi biner yang dijalankan CPU |
| Compiler | Program penerjemah source code |
| Linker | Program penggabung object file dan library |
| Frontend | Bagian compiler yang membaca bahasa sumber |
| Backend | Bagian compiler yang menghasilkan kode target |
| Optimization | Proses meningkatkan efisiensi program |
| Pass | Tahapan analisis atau transformasi program |
| PHI Node | Instruksi pemilihan nilai berdasarkan predecessor |
| Alignment | Persyaratan penempatan alamat memori |
| Null Terminator | Byte nol penanda akhir C string |
| Undefined Behavior | Kondisi yang tidak memiliki perilaku terjamin |

---

# Penutup

LLVM IR merupakan salah satu teknologi penting dalam dunia
compiler dan pemrograman tingkat rendah.

Walaupun sintaksnya terlihat lebih rumit dibandingkan bahasa
pemrograman tingkat tinggi, LLVM IR memberikan pemahaman yang
lebih mendalam mengenai bagaimana program direpresentasikan,
dioptimalkan, dan diterjemahkan menjadi kode mesin.

Untuk menguasai LLVM, fokuslah terlebih dahulu pada konsep-konsep
berikut:

1. Tipe data.
2. Instruksi.
3. Basic block.
4. Memori.
5. Pointer.
6. Control flow.
7. Fungsi.
8. Static Single Assignment.
9. PHI Node.
10. Optimasi.

Setelah memahami konsep tersebut, kita dapat melanjutkan ke
pembuatan compiler dan bahasa pemrograman sendiri menggunakan
LLVM API.

> Belajar LLVM bukan hanya belajar menulis instruksi tingkat
> rendah, tetapi juga belajar memahami bagaimana sebuah bahasa
> pemrograman bekerja dari dalam.

---

**Selamat belajar LLVM!**
