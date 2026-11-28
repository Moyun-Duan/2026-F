#include "cli.h"
#include "app.h"
#include "dpll.h"
#include "lcd.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CLI_RX_SIZE 128u
#define CLI_LINE_SIZE 64u

static uint8_t  s_rx_byte;
static volatile uint8_t s_rx[CLI_RX_SIZE];
static volatile uint16_t s_head;
static volatile uint16_t s_tail;
static char s_line[CLI_LINE_SIZE];
static uint16_t s_len;

static void uart_tx(const uint8_t *p, uint16_t n)
{
    uint16_t i;

    for (i = 0u; i < n; i++) {
        while (USART_GetFlagStatus(USART1, USART_FLAG_TXE) == RESET) {
        }
        USART_SendData(USART1, p[i]);
    }
}

void cli_printf(const char *fmt, ...)
{
    char buf[96];
    va_list ap;
    int n;

    va_start(ap, fmt);
    n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n > 0) {
        if (n > (int)sizeof(buf) - 1) {
            n = (int)sizeof(buf) - 1;
        }
        uart_tx((const uint8_t *)buf, (uint16_t)n);
    }
}

void cli_init(void)
{
    s_head = 0u;
    s_tail = 0u;
    s_len = 0u;
    cli_printf("\r\n2026F DPLL basic 1-4 ready\r\n> ");
}

static void push_rx(uint8_t b)
{
    uint16_t next = (uint16_t)((s_head + 1u) % CLI_RX_SIZE);
    if (next != s_tail) {
        s_rx[s_head] = b;
        s_head = next;
    }
}

static int pop_rx(uint8_t *b)
{
    if (s_tail == s_head) {
        return 0;
    }
    *b = s_rx[s_tail];
    s_tail = (uint16_t)((s_tail + 1u) % CLI_RX_SIZE);
    return 1;
}

void cli_rx_isr(void)
{
    if (USART_GetFlagStatus(USART1, USART_FLAG_ORE) != RESET) {
        (void)USART_ReceiveData(USART1);
        return;
    }
    if (USART_GetFlagStatus(USART1, USART_FLAG_RXNE) != RESET) {
        s_rx_byte = (uint8_t)USART_ReceiveData(USART1);
        push_rx(s_rx_byte);
    }
}

static void print_status(void)
{
    dpll_snapshot_t s;
    int32_t e100, tq10, td10, g1000;

    dpll_get_snapshot(&s);
    e100 = (int32_t)(s.phase_err * 100.0f);
    tq10 = (int32_t)(dpll_get_trim_q() * 10.0f);
    td10 = (int32_t)(dpll_get_trim_d() * 10.0f);
    g1000 = (int32_t)(dpll_get_gain() * 1000.0f + 0.5f);

    cli_printf("mode=%u amp=%u n=%u signal=%u locked=%u\r\n",
               (unsigned)s.mode, (unsigned)(s.amp_index + 1u), (unsigned)s.n,
               (unsigned)s.signal_ok, (unsigned)s.locked);
    cli_printf("fx=%lu Hz fy=%lu Hz\r\n",
               (unsigned long)(uint32_t)(s.f_ref + 0.5f),
               (unsigned long)(uint32_t)(s.f_ref * (float)s.n + 0.5f));
    cli_printf("err=%c%ld.%02ld deg target=%ld deg pow=%04X\r\n",
               (e100 < 0) ? '-' : '+', (long)(abs(e100) / 100), (long)(abs(e100) % 100),
               (long)((int32_t)s.target_deg), (unsigned)s.pow_word);
    cli_printf("asf=%04X ftw=%08lX fsys=%lu Hz\r\n",
               (unsigned)s.asf, (unsigned long)s.ftw,
               (unsigned long)(uint32_t)(dpll_get_fsys() + 0.5f));
    cli_printf("trimq=%c%ld.%01ld trimd=%c%ld.%01ld gain=%ld.%03ld\r\n",
               (tq10 < 0) ? '-' : '+', (long)(abs(tq10) / 10), (long)(abs(tq10) % 10),
               (td10 < 0) ? '-' : '+', (long)(abs(td10) / 10), (long)(abs(td10) % 10),
               (long)(g1000 / 1000), (long)(g1000 % 1000));
    {
        settings_t st;
        int32_t qs10, ds10;
        app_get_settings(&st);
        qs10 = (int32_t)(st.trim_q_slope * 10.0f);
        ds10 = (int32_t)(st.trim_d_slope * 10.0f);
        cli_printf("slope q=%c%ld.%01ld d=%c%ld.%01ld deg/100k\r\n",
                   (qs10 < 0) ? '-' : '+', (long)(abs(qs10) / 10), (long)(abs(qs10) % 10),
                   (ds10 < 0) ? '-' : '+', (long)(abs(ds10) / 10), (long)(abs(ds10) % 10));
    }
}

static void run_line(char *line)
{
    char *cmd;
    char *arg;

    cmd = strtok(line, " \t");
    if (cmd == NULL) {
        return;
    }
    arg = strtok(NULL, " \t");

    if (strcmp(cmd, "help") == 0) {
        cli_printf("mode q|d|a | amp 1-4 | tq <deg> | td <deg> | gain <x> | fsys <Hz> | status | save | reset\r\n");
    } else if (strcmp(cmd, "status") == 0) {
        print_status();
        cli_printf("lcd stage=%u id=%04X bcr=%08lX btr=%08lX ahb=%08lX\r\n",
                   (unsigned)lcd_get_stage(), (unsigned)lcd_get_id(),
                   (unsigned long)lcd_get_bcr(), (unsigned long)lcd_get_btr(),
                   (unsigned long)lcd_get_ahbenr());
    } else if (strcmp(cmd, "mode") == 0) {
        if (arg == NULL) {
            cli_printf("mode q|d|a\r\n");
        } else if (arg[0] == 'q') {
            app_set_mode(DPLL_MODE_QUAD);
        } else if (arg[0] == 'd') {
            app_set_mode(DPLL_MODE_DOUBLE);
        } else if (arg[0] == 'a') {
            app_set_mode(DPLL_MODE_AMP);
        }
    } else if (strcmp(cmd, "amp") == 0) {
        if (arg != NULL) {
            int v = atoi(arg);
            if ((v >= 1) && (v <= 4)) {
                app_set_amp((uint8_t)(v - 1));
            }
        }
    } else if (strcmp(cmd, "tq") == 0) {
        if (arg != NULL) {
            app_set_trim_q((float)atof(arg));
        }
    } else if (strcmp(cmd, "td") == 0) {
        if (arg != NULL) {
            app_set_trim_d((float)atof(arg));
        }
    } else if (strcmp(cmd, "tqs") == 0) {
        if (arg != NULL) {
            app_set_trim_q_slope((float)atof(arg));
        }
    } else if (strcmp(cmd, "tds") == 0) {
        if (arg != NULL) {
            app_set_trim_d_slope((float)atof(arg));
        }
    } else if (strcmp(cmd, "gain") == 0) {
        if (arg != NULL) {
            app_set_gain((float)atof(arg));
        }
    } else if (strcmp(cmd, "fsys") == 0) {
        if (arg != NULL) {
            app_set_fsys((float)atof(arg));
        }
    } else if (strcmp(cmd, "save") == 0) {
        app_save_settings();
        cli_printf("saved\r\n");
    } else if (strcmp(cmd, "reset") == 0) {
        NVIC_SystemReset();
    } else {
        cli_printf("?\r\n");
    }
    cli_printf("> ");
}

void cli_task(void)
{
    uint8_t b;

    while (pop_rx(&b) != 0) {
        if ((b == '\r') || (b == '\n')) {
            if (s_len > 0u) {
                s_line[s_len] = '\0';
                run_line(s_line);
                s_len = 0u;
            }
        } else if ((b == 8u) || (b == 127u)) {
            if (s_len > 0u) {
                s_len--;
            }
        } else if (s_len < (CLI_LINE_SIZE - 1u)) {
            s_line[s_len++] = (char)b;
        }
    }
}
