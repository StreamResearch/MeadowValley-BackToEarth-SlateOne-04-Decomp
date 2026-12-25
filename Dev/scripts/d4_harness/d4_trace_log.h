#pragma once

#include <stddef.h>
#include <stdint.h>

#include "harvestmoonbtn_types.h"

typedef struct D4TraceFrame {
    uint32_t frame_index;
    char scene_id[32];
    uint32_t prng_seed;
    uint32_t clock_packed;
    uint32_t gte_ctrl_digest;
    uint32_t gte_data_digest;
    uint32_t event_flags_word0;
    uint32_t player_state_digest;
} D4TraceFrame;

typedef struct D4TraceBuffer {
    D4TraceFrame frames[64];
    int count;
} D4TraceBuffer;

uint32_t d4_fnv1a32(const void *buf, size_t len);
uint32_t d4_pack_clock(const HmCalendarClock *clk);
void d4_trace_record_frame(D4TraceBuffer *buf, uint32_t frame_index, const char *scene_id, const HmPlayerState *pstate);
uint32_t d4_trace_scene_digest(const D4TraceBuffer *buf, const char *scene_id);
int d4_trace_write_json(const char *path, const D4TraceBuffer *buf);
