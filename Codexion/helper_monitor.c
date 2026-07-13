#include "codexion_header.h"

long get_time_in_ms(t_sim *sim)
{
    (void)sim;
    struct timespec ts;
    long time_in_ms;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    time_in_ms = (ts.tv_sec * 1000) + (ts.tv_nsec / 1000000);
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
                if (elapsed >= sim->time_to_burnout)
                {
                    pthread_mutex_lock(&sim->log_mutex);
                    printf("%ld %d burned out\n", now - sim->start_time, c->id + 1);
                    pthread_mutex_unlock(&sim->log_mutex);
                    c->state = BURNED_OUT;
                    end_simulation(sim, c->id);
                    for (int j = 0; j < sim->number_of_coders; j++)
                    {
                        pthread_mutex_lock(&sim->dongles[j].mutex);
                        pthread_cond_broadcast(&sim->dongles[j].cond);
                        pthread_mutex_unlock(&sim->dongles[j].mutex);
                    }
                    break;
                }
            }
            i++;
        }
        usleep(1000); // para no consumir CPU em exceso
    }
    return NULL;
}
