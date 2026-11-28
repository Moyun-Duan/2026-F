#include "settings.h"
#include <string.h>
#include <stddef.h>

static uint32_t crc32(const uint8_t *p, uint32_t n)
{
    uint32_t c = 0xFFFFFFFFu;
    uint32_t i;
    uint8_t k;

    for (i = 0; i < n; i++) {
        c ^= p[i];
        for (k = 0; k < 8u; k++) {
            uint32_t mask = (uint32_t)(-(int32_t)(c & 1u));
            c = (c >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~c;
}

void settings_defaults(settings_t *s)
{
    memset(s, 0, sizeof(*s));
    s->magic = SETTINGS_MAGIC;
    s->version = 2u;
    s->trim_q = 0.0f;
    s->trim_d = 0.0f;
    s->trim_q_slope = 0.0f;
    s->trim_d_slope = 0.0f;
    s->gain = 1.0f;
    s->fsys = AD_FSYS_1G;
    s->mode = 0u;      /* QUAD */
    s->amp_index = 3u; /* 8 div */
    s->crc = crc32((const uint8_t *)s, offsetof(settings_t, crc));
}

bool settings_load(settings_t *s)
{
    const settings_t *f = (const settings_t *)SETTINGS_FLASH_ADDR;
    uint32_t crc = crc32((const uint8_t *)f, offsetof(settings_t, crc));

    if ((f->magic == SETTINGS_MAGIC) && (f->crc == crc) && (f->version == 2u)) {
        *s = *f;
        return true;
    }
    settings_defaults(s);
    return false;
}

bool settings_save(const settings_t *s)
{
    settings_t t = *s;
    bool ok = true;

    t.magic = SETTINGS_MAGIC;
    t.version = 2u;
    t.crc = crc32((const uint8_t *)&t, offsetof(settings_t, crc));

    FLASH_Unlock();
    FLASH_ClearFlag(FLASH_FLAG_EOP | FLASH_FLAG_PGERR | FLASH_FLAG_WRPRTERR);
    if (FLASH_ErasePage(SETTINGS_FLASH_ADDR) != FLASH_COMPLETE) {
        ok = false;
    }
    if (ok) {
        const uint8_t *p = (const uint8_t *)&t;
        uint32_t i;

        for (i = 0; i < sizeof(t); i += 4u) {
            uint32_t w;
            memcpy(&w, p + i, 4u);
            if (FLASH_ProgramWord(SETTINGS_FLASH_ADDR + i, w) != FLASH_COMPLETE) {
                ok = false;
                break;
            }
        }
    }
    FLASH_Lock();
    return ok;
}
