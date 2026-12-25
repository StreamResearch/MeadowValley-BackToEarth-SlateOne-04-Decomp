/* Deterministic D4 multi-frame trace recorder and FNV-1a digest serializer. */
#include <stdio.h>
#include <string.h>

#include "d4_trace_log.h"
#include "parity_harness.h"

uint32_t d4_fnv1a32(const void *buf, size_t len) {
    const uint8_t *p = (const uint8_t *)buf;
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < len; i++) {
        h ^= (uint32_t)p[i];
        h *= 16777619u;
    }
    return h;
}

uint32_t d4_pack_clock(const HmCalendarClock *clk) {
    if (!clk) return 0u;
    return ((uint32_t)clk->season << 24)
        | ((uint32_t)(clk->day & 0x3Fu) << 18)
        | ((uint32_t)(clk->day_of_week & 0x7u) << 15)
        | ((uint32_t)(clk->hour & 0x1Fu) << 10)
        | (uint32_t)(clk->minute & 0x3FFu);
}

void d4_trace_record_frame(D4TraceBuffer *buf, uint32_t frame_index, const char *scene_id, const HmPlayerState *pstate) {
    if (!buf || buf->count >= 64) return;
    D4TraceFrame *f = &buf->frames[buf->count++];
    memset(f, 0, sizeof(*f));
    f->frame_index = frame_index;
    if (scene_id) strncpy(f->scene_id, scene_id, sizeof(f->scene_id) - 1u);
    f->prng_seed = g_hm_prng_seed;
    f->clock_packed = d4_pack_clock(&g_farm_calendar_clock);
    f->gte_ctrl_digest = d4_fnv1a32(g_gte_ctrl, sizeof(g_gte_ctrl));
    f->gte_data_digest = d4_fnv1a32(g_gte_data, sizeof(g_gte_data));
    f->event_flags_word0 = g_hm_event_flags_bitset[0];
    f->player_state_digest = pstate ? d4_fnv1a32(pstate, sizeof(*pstate)) : 0u;
}

uint32_t d4_trace_scene_digest(const D4TraceBuffer *buf, const char *scene_id) {
    if (!buf || !scene_id) return 0u;
    uint32_t h = 2166136261u;
    for (int i = 0; i < buf->count; i++) {
        const D4TraceFrame *f = &buf->frames[i];
        if (strcmp(f->scene_id, scene_id) != 0) continue;
        uint32_t row[7] = {
            f->frame_index, f->prng_seed, f->clock_packed, f->gte_ctrl_digest,
            f->gte_data_digest, f->event_flags_word0, f->player_state_digest,
        };
        const uint8_t *raw = (const uint8_t *)row;
        for (size_t k = 0; k < sizeof(row); k++) {
            h ^= (uint32_t)raw[k];
            h *= 16777619u;
        }
    }
    return h;
}

int d4_trace_write_json(const char *path, const D4TraceBuffer *buf) {
    if (!path || !buf) return 0;
    FILE *fp = fopen(path, "wb");
    if (!fp) return 0;
    fprintf(fp, "{\"schemaVersion\": 2, \"frameCount\": %d, \"frames\": [", buf->count);
    for (int i = 0; i < buf->count; i++) {
        const D4TraceFrame *f = &buf->frames[i];
        fprintf(
            fp,
            "%s{\"frameIndex\": %u, \"sceneId\": \"%s\", \"prngSeed\": \"0x%08x\", "
            "\"clockPacked\": \"0x%08x\", \"gteCtrlDigest\": \"0x%08x\", "
            "\"gteDataDigest\": \"0x%08x\", \"eventFlagsWord0\": \"0x%08x\", "
            "\"playerStateDigest\": \"0x%08x\"}",
            i ? ", " : "",
            (unsigned)f->frame_index, f->scene_id, (unsigned)f->prng_seed,
            (unsigned)f->clock_packed, (unsigned)f->gte_ctrl_digest,
            (unsigned)f->gte_data_digest, (unsigned)f->event_flags_word0,
            (unsigned)f->player_state_digest
        );
    }
    fprintf(fp, "]}\n");
    fclose(fp);
    return 1;
}
