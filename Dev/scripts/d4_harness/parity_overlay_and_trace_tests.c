/* Clean-room D4 overlay, sprite 0x0E, NPC affection, COP2 RTPT/AVSZ4/OP, and trace assertions. */
#include <string.h>

#include "d4_trace_log.h"
#include "parity_harness.h"

static int32_t d4_npc_alt_scale_cb(void) { return 1; }

static int test_gte_rtpt_and_avsz4_q12_parity(void) {
    memset(g_gte_ctrl, 0, sizeof(g_gte_ctrl));
    memset(g_gte_data, 0, sizeof(g_gte_data));
    MATRIX rot = {{{4096, 0, 0}, {0, 4096, 0}, {0, 0, 4096}}, 0, {0, 0, 1000}};
    gte_SetRotMatrix(&rot);
    gte_SetTransMatrix(&rot);
    gte_ldH(500);
    gte_ldOFX(160 << 16);
    gte_ldOFY(120 << 16);
    gte_ldZSF4(0x100);
    setCopReg(2, 0, hm_gte_pack16(100, -50));
    setCopReg(2, 1, 0u);
    setCopReg(2, 2, hm_gte_pack16(-100, 50));
    setCopReg(2, 3, 1000u);
    setCopReg(2, 4, hm_gte_pack16(0, 0));
    setCopReg(2, 5, 3000u);
    gte_rtpt_b();
    gte_avsz4_b();
    long avg_otz = 0;
    gte_stotz(&avg_otz);

    setCopReg(2, 9, 100u);
    setCopReg(2, 10, 200u);
    setCopReg(2, 11, 300u);
    gte_op12_b();
    int op_ok = ((int32_t)getCopReg(2, 9) == 100) && ((int32_t)getCopReg(2, 10) == -200) && ((int32_t)getCopReg(2, 11) == 100);
    return (avg_otz == 437L) && op_ok && ((getCopControlWord(2, 31) & 0x80000000u) == 0u);
}

static int test_gte_clut_lerp_and_vec3_parity(void) {
    s32 src[3] = {10, 20, 30}, base[3] = {2, 4, 6}, out[3] = {0, 0, 0};
    s32 copy[3] = {0, 0, 0};
    hm_clut_lerp_rgb_triple(5, 10, src, base, out);
    gfx_vec3_copy((u32 *)copy, (u32 *)src);
    gfx_vec3_sub(copy, base);
    return (out[0] == 6) && (out[1] == 12) && (out[2] == 18) && (copy[0] == 8) && (copy[1] == 16) && (copy[2] == 24);
}

static int test_sprite_0x0e_frame_progression(void) {
    s16 anim_hdr[4] = {2, 0, 2, 20};
    uint8_t frames[20];
    memset(frames, 0, sizeof(frames));
    frames[6] = 1u; frames[7] = 0u;
    frames[16] = 1u; frames[17] = 0u;
    HmSpriteActor actor;
    memset(&actor, 0, sizeof(actor));
    actor.sec3_ptr = (void *)anim_hdr;
    actor.sec4_ptr = (void *)frames;
    g_gfx_sprite_0x0e_frame_value = 0u;
    hm_sprite_step_0x0e_frame(&actor);
    int loop_ok = (actor.frame_idx == 1u) && (actor.frame_timer == 0u) && ((actor.anim_flags & 0x100u) == 0u);
    hm_sprite_step_0x0e_frame(&actor);
    int wrap_ok = (actor.frame_idx == 0u) && ((actor.anim_flags & 0x200u) != 0u);
    frames[17] = 0xFFu;
    actor.frame_idx = 1u;
    actor.frame_timer = 0u;
    hm_sprite_step_0x0e_frame(&actor);
    int clamp_ok = (actor.frame_idx == 1u) && (actor.frame_timer == 1u) && ((actor.anim_flags & 0x100u) != 0u);
    actor.flags = 4u;
    hm_sprite_step_0x0e_frame(&actor);
    return loop_ok && wrap_ok && clamp_ok && (actor.frame_idx == 1u);
}

static int test_p11_seed_bag_and_axis_sign_parity(void) {
    s16 timer[2] = {3, 29};
    p11_core_step_4phase_frame_timer(timer);
    int timer_ok = (timer[0] == 0) && (timer[1] == 0);
    int seed_ok = (p11_field_is_item_seed_bag(0x7Du) == 1u)
        && (p11_field_is_item_seed_bag(0x82u) == 1u)
        && (p11_field_is_item_seed_bag(0x83u) == 0u)
        && (p11_field_get_seed_season_index(0x72) == 2);
    int axis_ok = (p11_field_compare_axis_sign(10, 10) == 0)
        && (p11_field_compare_axis_sign(5, 10) == 1)
        && (p11_field_compare_axis_sign(12, 10) == 2);
    return timer_ok && seed_ok && axis_ok;
}

static int test_p11_npc_affection_daily_step(void) {
    for (int i = 0; i < 18; i++) g_core_dispatch_scene_fx_callback_jtbl_ptr_1[i] = d4_npc_alt_scale_cb;
    memset(g_npc_actor_tbl_base, 0, sizeof(s16) * 37 * 0xEA);
    g_npc_actor_tbl_base[1] = 3;
    g_npc_actor_tbl_base[0xF] = 0x400;
    s16 *npc3 = g_npc_actor_tbl_base + 3 * 0xEA;
    npc3[2] = 1000;
    npc3[0xF] = 0x600;
    g_core_calendar_event_flags_daily_scene_counter = 3u;
    g_hm_prng_seed = 0x55AA1234u;
    hm_event_flag_set(0x4Bu, 0);
    p11_core_step_daily_npc_affection();
    return (g_npc_actor_tbl_base[1] == 4)
        && (npc3[2] == 1200)
        && (hm_event_flag_get(0x4Bu) == 1u)
        && ((g_npc_actor_tbl_base[0xF] & 0x600) == 0)
        && ((npc3[0xF] & 0x600) == 0);
}

static int test_ovl15_diary_calendar_clock_pack(void) {
    HmCalendarClock clk;
    memset(&clk, 0, sizeof(clk));
    clk.season = 2u; clk.day = 14u; clk.day_of_week = 3u; clk.hour = 18u; clk.minute = 30u;
    u32 packed = d4_pack_clock(&clk);
    return ((packed >> 24) == 2u) && (((packed >> 18) & 0x3Fu) == 14u)
        && (((packed >> 15) & 0x7u) == 3u) && (((packed >> 10) & 0x1Fu) == 18u)
        && ((packed & 0x3FFu) == 30u);
}

static void sim_scene(D4TraceBuffer *buf, const char *scene, uint32_t seed, u16 season, u16 day, u16 hour, int mode) {
    HmPlayerState ps;
    memset(&ps, 0, sizeof(ps));
    memset(g_gte_ctrl, 0, sizeof(g_gte_ctrl));
    memset(g_gte_data, 0, sizeof(g_gte_data));
    MATRIX rot = {{{4096, 0, 0}, {0, 4096, 0}, {0, 0, 4096}}, 0, {0, 0, 1000}};
    gte_SetRotMatrix(&rot);
    gte_SetTransMatrix(&rot);
    gte_ldH(500);
    gte_ldOFX(160 << 16);
    gte_ldOFY(120 << 16);
    ps.action_sub_vars[10] = 6u;
    g_hm_prng_seed = seed;
    memset(&g_farm_calendar_clock, 0, sizeof(g_farm_calendar_clock));
    g_farm_calendar_clock.season = season;
    g_farm_calendar_clock.day = day;
    g_farm_calendar_clock.day_of_week = (u16)(day % 7u);
    g_farm_calendar_clock.hour = hour;
    g_hm_event_flags_bitset[0] = 0u;
    g_farm_current_weather = (s16)(mode & 1);
    for (uint32_t f = 0; f < 8u; f++) {
        (void)hm_prng_next(100u);
        g_farm_calendar_clock.minute = (u16)(f * 10u);
        if (mode == 0) {
            SVECTOR pt = {(s16)(20 + (int)f * 5), -30, 0, 0};
            (void)gfx_gte_rtps_get_otz(&pt);
            ps.tool_exp_and_timers[0] = (u16)p11_field_calc_effective_stamina_cost(4);
            hm_event_flag_set(f, 1);
        } else if (mode == 1) {
            s16 t[2] = {(s16)(f & 3u), 29};
            p11_core_step_4phase_frame_timer(t);
            ps.action_sub_vars[0] = (u16)t[0];
            hm_event_flag_set(8u + f, 1);
        } else if (mode == 2) {
            p11_field_add_tool_experience(&ps, 25);
            if (p11_field_is_item_seed_bag((s16)(0x7Du + (f % 6u)))) hm_event_flag_set(16u + f, 1);
        } else {
            ps.action_sub_vars[1] = (u16)p11_field_compare_axis_sign((s32)f, 4);
            hm_event_flag_set(24u + f, 1);
        }
        d4_trace_record_frame(buf, f, scene, &ps);
    }
}

static int verify_scene_deterministic(D4TraceBuffer *main_buf, const char *scene, uint32_t seed, u16 season, u16 day, u16 hour, int mode) {
    D4TraceBuffer check_buf;
    memset(&check_buf, 0, sizeof(check_buf));
    int before = main_buf->count;
    sim_scene(main_buf, scene, seed, season, day, hour, mode);
    sim_scene(&check_buf, scene, seed, season, day, hour, mode);
    uint32_t d1 = d4_trace_scene_digest(main_buf, scene);
    uint32_t d2 = d4_trace_scene_digest(&check_buf, scene);
    return (main_buf->count == before + 8) && (d1 != 0u) && (d1 == d2);
}

int d4_run_overlay_and_trace_tests(const char *trace_out, D4ParityResult *out, int max_out) {
    if (!out || max_out < 10) return 0;
    D4TraceBuffer tbuf;
    memset(&tbuf, 0, sizeof(tbuf));
    out[0] = (D4ParityResult){"gte_rtpt_and_avsz4_q12_parity", test_gte_rtpt_and_avsz4_q12_parity()};
    out[1] = (D4ParityResult){"gte_clut_lerp_and_vec3_parity", test_gte_clut_lerp_and_vec3_parity()};
    out[2] = (D4ParityResult){"sprite_0x0e_frame_progression", test_sprite_0x0e_frame_progression()};
    out[3] = (D4ParityResult){"p11_seed_bag_and_axis_sign_parity", test_p11_seed_bag_and_axis_sign_parity()};
    out[4] = (D4ParityResult){"p11_npc_affection_daily_step", test_p11_npc_affection_daily_step()};
    out[5] = (D4ParityResult){"ovl15_diary_calendar_clock_pack", test_ovl15_diary_calendar_clock_pack()};
    out[6] = (D4ParityResult){"trace_scene_1_day1_ranch_intro", verify_scene_deterministic(&tbuf, "day1_ranch_intro", 0x13572468u, 0u, 2u, 6u, 0)};
    out[7] = (D4ParityResult){"trace_scene_2_town_festival", verify_scene_deterministic(&tbuf, "town_festival", 0x24681357u, 0u, 8u, 10u, 1)};
    out[8] = (D4ParityResult){"trace_scene_3_crop_growth", verify_scene_deterministic(&tbuf, "crop_growth", 0x9ABCDEF0u, 1u, 12u, 7u, 2)};
    out[9] = (D4ParityResult){"trace_scene_4_diary_save_load", verify_scene_deterministic(&tbuf, "diary_save_load", 0xCAFEBABEu, 2u, 21u, 21u, 3)};
    if (trace_out && trace_out[0] != '\0') (void)d4_trace_write_json(trace_out, &tbuf);
    return 10;
}
