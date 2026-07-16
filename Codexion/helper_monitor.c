#include "codexion_header.h"

long get_time_in_ms(t_sim *sim)
{
    struct timeval tv;
    (void)sim;
    gettimeofday(&tv, NULL);
    long time_in_ms;
    time_in_ms = (tv.tv_sec * 1000) + (tv.tv_usec / 1000);
    return time_in_ms;
}

void *monitor_routine(void *arg)
{
    t_sim * sim = (t_sim *)arg;

    while (!is_simulation_ended(sim))
    {
        long now = get_time_in_ms(sim);
        int i;
        i = 0;
        while(i < sim->number_of_coders)
        {
            t_coder *c = &sim->coders[i];

            if (c->state != BURNED_OUT)
            {
                long elapsed;
                elapsed = now - c->last_compile_start;
                if (elapsed > sim->time_to_burnout)
                {
                    printf("Coder %d burned out!\n", c->id);
                    c->state = BURNED_OUT;
                    end_simulation(sim, c->id);
                    break;
                }
            }
            i++;
        }
        usleep(1000); // para no consumir CPU em exceso
    }
    return NULL;
}
