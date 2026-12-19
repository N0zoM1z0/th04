// Normal-core observer for the position-independence route comparison.
//
// It recognizes MAIN and MAINE by their relocated entry bytes and follows
// load-relative code addresses from the capture profile. At the shared RETF of
// input_reset_sense()/input_sense() it writes a fixed pulse train to key_det,
// and at the gameplay loop's logical frame boundary a fixed input tape while
// clearing player_is_hit. Every program under comparison therefore receives
// the same guest-visible input at the same logical points. Each MAIN frame and
// each MAINE input sample logs scalar state and one hash per actor pool, and
// every fourth MAIN frame and every MAINE sample hashes of VRAM.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "vga.h"

namespace th04_route_observer {
struct Span { unsigned offset, size; };
struct Program {
    char name[16];
    unsigned char signature[32];
    unsigned dgroup, input_return, key_det, boundary, is_hit;
    std::vector<Span> fields, pools;
};
static std::vector<Program> programs;
static Program *current = nullptr;
static FILE *trace = nullptr;
static bool enabled = false;
static unsigned load_segment = 0, process = 0;
static unsigned long long samples = 0, frames = 0;

static void fail(const char *reason) {
    fprintf(stderr, "TH04_ROUTE_OBSERVER_ERROR %s\n", reason);
    exit(91);
}
static unsigned char *host(unsigned linear) {
    if (linear >= 0xa0000u) fail("non-conventional address");
    unsigned physical = linear;
    if (cpu.cr0 & 0x80000000u) {
        const unsigned directory = *(uint32_t *)(MemBase + (paging.cr3 & 0xfffff000u) + (linear >> 22)*4);
        if (!(directory & 1u)) fail("page directory absent");
        if (directory & 0x80u) physical = (directory & 0xffc00000u) + (linear & 0x3fffffu);
        else {
            const unsigned page = *(uint32_t *)(MemBase + (directory & 0xfffff000u) + ((linear >> 12)&1023u)*4);
            if (!(page & 1u)) fail("page absent");
            physical = (page & 0xfffff000u) + (linear & 4095u);
        }
    }
    if (physical >= MEM_TotalPages() * 4096u) fail("non-RAM address");
    return MemBase + physical;
}
static unsigned word(unsigned linear) { return *host(linear) | (*host(linear+1) << 8); }
static void put_word(unsigned linear, unsigned value) {
    *host(linear) = (unsigned char)value;
    *host(linear+1) = (unsigned char)(value >> 8);
}
static void init() {
    const char *profile = getenv("TH04_ROUTE_PROFILE"), *output = getenv("TH04_ROUTE_TRACE");
    if (!profile || !output) return;
    FILE *input = fopen(profile, "r");
    unsigned count;
    if (!input || fscanf(input, "%u", &count) != 1) fail("profile");
    while (count--) {
        Program program;
        unsigned fields, pools;
        if (fscanf(input, "%15s %x %x %x %x %x %u %u", program.name, &program.dgroup, &program.input_return,
                   &program.key_det, &program.boundary, &program.is_hit, &fields, &pools) != 8) fail("program");
        for (unsigned i = 0; i < 32; ++i) {
            unsigned value;
            if (fscanf(input, "%2x", &value) != 1) fail("signature");
            program.signature[i] = (unsigned char)value;
        }
        while (fields + pools) {
            Span span;
            if (fscanf(input, "%x %u", &span.offset, &span.size) != 2) fail("span");
            if (fields) { program.fields.push_back(span); --fields; }
            else { program.pools.push_back(span); --pools; }
        }
        programs.push_back(program);
    }
    fclose(input);
    trace = fopen(output, "wx");
    if (!trace) fail("trace must be fresh");
    enabled = true;
}
static unsigned tape(unsigned long long frame) {
    static const unsigned moves[] = {0, 4, 8, 2, 4, 8, 1, 2, 5, 9, 6, 10, 0, 2, 4, 8};
    unsigned long long mixed = (frame / 20 + 1) * 0x9E3779B97F4A7C15ull;
    unsigned value = 0x20 | moves[(mixed >> 40) & 15];
    if (frame % 2400 >= 1500 && frame % 2400 < 1504) value |= 0x10;
    return value;
}
static void attach(unsigned segment) {
    for (Program &program : programs) {
        if (word(segment*16+1) != ((segment+program.dgroup) & 65535u)) continue;
        bool match = true;
        for (unsigned i = 3; i < 32 && match; ++i) match = *host(segment*16+i) == program.signature[i];
        if (!match) continue;
        current = &program;
        load_segment = segment;
        samples = frames = 0;
        fprintf(trace, "L %u %s\n", ++process, program.name);
        fprintf(stderr, "TH04_ROUTE_LOAD %u %s %04x\n", process, program.name, segment);
    }
}
static unsigned fnv(const unsigned char *bytes, unsigned size, unsigned hash) {
    while (size--) hash = (hash ^ *bytes++) * 16777619u;
    return hash;
}
static void log_video() {
    // Rows 0 to 399 of both pages and the text layer, then the 768 bytes
    // behind row 399 of every plane, which are never displayed.
    unsigned shown = fnv(vga.mem.linear, PC98_VRAM_GRAPHICS_OFFSET, 2166136261u), hidden = 2166136261u;
    for (unsigned half = 0; half < 8; ++half) {
        const unsigned char *plane = vga.mem.linear + PC98_VRAM_GRAPHICS_OFFSET + half*PC98_VRAM_PAGEFLIP_SIZE;
        shown = fnv(plane, 32000, shown);
        hidden = fnv(plane + 32000, PC98_VRAM_PAGEFLIP_SIZE - 32000, hidden);
    }
    fprintf(trace, " V%08x H%08x", shown, hidden);
}
static void log(char kind, unsigned data, bool video) {
    fprintf(trace, "%c %llu %llu", kind, frames, samples);
    for (const Span &span : current->fields) {
        fputc(' ', trace);
        for (unsigned i = 0; i < span.size; ++i) fprintf(trace, "%02x", *host(data+span.offset+i));
    }
    for (const Span &span : current->pools) {
        unsigned hash = 2166136261u;
        for (unsigned i = 0; i < span.size; ++i) hash = fnv(host(data+span.offset+i), 1, hash);
        fprintf(trace, " %08x", hash);
    }
    if (video) log_video();
    fputc('\n', trace);
}
// TH04_ROUTE_DUMP lists MAIN frames or MAINE samples (m123, e123) whose
// complete VRAM and DGROUP are also written out.
static void dump_video(char program, unsigned long long count) {
    static const char *list = getenv("TH04_ROUTE_DUMP");
    for (const char *at = list; at && *at; at = strchr(at, ',') ? strchr(at, ',') + 1 : nullptr) {
        if (*at != program || strtoull(at + 1, nullptr, 10) != count) continue;
        char path[64];
        snprintf(path, sizeof(path), "vram-%c%llu.bin", program, count);
        FILE *file = fopen(path, "wb");
        if (!file || fwrite(vga.mem.linear, 0x44000, 1, file) != 1) fail("VRAM dump");
        fclose(file);
        // The program's DGROUP, to identify what was drawn.
        snprintf(path, sizeof(path), "dgroup-%c%llu.bin", program, count);
        file = fopen(path, "wb");
        const unsigned data = (load_segment + current->dgroup)*16u;
        for (unsigned i = 0; file && i < 0x10000; ++i) fputc(*host(data + i), file);
        if (file) fclose(file);
    }
}
static void observe() {
    static bool initialized = false;
    if (!initialized) { initialized = true; init(); }
    if (!enabled) return;
    if (reg_ebx == 0x54483034u && (reg_eax == 0x444F4E45u || reg_eax == 0x4641494Cu)) {
        if (reg_eax != 0x444F4E45u) fail("fixture");
        fprintf(trace, "E %u", process);
        log_video();
        fputc('\n', trace);
        fclose(trace);
        fprintf(stderr, "TH04_ROUTE_COMPLETE\n");
        exit(0);
    }
    const unsigned ip = reg_eip & 65535u, cs_value = SegValue(cs);
    if (ip == 0 && cs_value*16u+32u <= 0xa0000u && (!cpu.pmode || (reg_flags & 0x20000u))) attach(cs_value);
    if (!current) return;
    const unsigned at = cs_value*16u + ip - load_segment*16u;
    const unsigned data = (load_segment + current->dgroup)*16u;
    if (at == current->input_return) {
        put_word(data + current->key_det, (samples++ & 15) < 8 ? 0 : 0x2020);
        if (!current->boundary) {
            log('S', data, true);
            dump_video('e', samples);
        }
    } else if (current->boundary && at == current->boundary) {
        put_word(data + current->key_det, tape(frames));
        *host(data + current->is_hit) = 0;
        log('F', data, frames % 4 == 0);
        dump_video('m', frames);
        ++frames;
    }
}
}
