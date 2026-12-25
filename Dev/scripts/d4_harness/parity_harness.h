#pragma once

#include <stddef.h>
#include <stdint.h>

#include "ghidra_compat.h"
#include "harvestmoonbtn_types.h"
#include "harvestmoonbtn_globals.h"
#include "hm_gte_cop2.h"

extern void sys_run_vsync_cb_and_swap(void);
extern void sys_set_vsync_stride(u8 stride);
extern u8 sys_get_vsync_stride(void);
extern void sys_set_draw_enable(u32 enabled);
extern void sys_set_frame_sync_flag(u32 flag);
extern s32 sys_get_highram_free_bytes(void);
extern u32 sys_get_highram_arena_ptr(void);
extern uint hm_prng_next(u32 mod_max);
extern uint hm_event_flag_get(u32 bit_idx);
extern u32 hm_event_flag_set(u32 bit_idx, s16 value);
extern uint hm_cd_init_afile_system(s32 load_toc);
extern void cd_stop_xa_stream(void);
extern u32 cd_send_xa_seek_cmd(u8 cd_cmd);
extern u32 hm_gte_project_svector_to_ot(s32 *out_screen, SVECTOR *world_pos);
extern u32 gfx_gte_rtps_get_otz(SVECTOR *vertex);
extern s32 p11_field_get_tool_family_index(s16 tool_id);
extern s32 p11_field_calc_effective_stamina_cost(s32 base_cost);
extern s32 p11_field_calc_fishing_tension_decay(s32 fish_timer);
extern s32 p11_field_calc_fishing_reel_power(s32 fish_timer);
extern void p11_field_add_tool_experience(HmPlayerState *player_state, s32 xp_delta);
extern void p11_core_step_4phase_frame_timer(s16 *anim_timer);
extern s32 p11_field_get_seed_season_index(s32 item_id);
extern bool32 p11_field_is_item_seed_bag(s16 item_id);
extern s32 p11_field_compare_axis_sign(s32 cur_coord, s32 target_coord);
extern void p11_core_step_daily_npc_affection(void);
extern void hm_sprite_step_0x0e_frame(HmSpriteActor *anim_data);
extern void hm_clut_lerp_rgb_triple(s32 base_val, s32 target_val, s32 *out_r, s32 *out_g, s32 *out_b);
extern void gfx_vec3_copy(u32 *dst, u32 *src);
extern void gfx_vec3_sub(s32 *dst, s32 *src);

typedef struct D4ParityResult {
    const char *name;
    int is_passed;
} D4ParityResult;

typedef struct D4SpyCounters {
    int reset_cb;
    int draw_sync;
    int cd_queue_busy;
    int gpu_swap;
    int ss_serial;
    int cd_ctrl;
    uint8_t last_cd_cmd;
} D4SpyCounters;

extern D4SpyCounters g_d4_spy;

uint32_t d4_rd_le32(const uint8_t *buf);
int d4_read_file_head(const char *path, uint8_t *buf, size_t max_len, size_t *out_total);
int d4_run_media_cd_tests(const char *standalone_dir, D4ParityResult *out, int max_out);
int d4_run_core_sys_tests(D4ParityResult *out, int max_out);
int d4_run_sim_and_gte_tests(D4ParityResult *out, int max_out);
int d4_run_overlay_and_trace_tests(const char *trace_out, D4ParityResult *out, int max_out);
