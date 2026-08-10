# include "codexion_header.h"

static void log_event(t_sim *sim, int coder_id, const char *message)
{
    long timestamp;

    timestamp = get_timestamp_ms() - sim->start_time;
    pthread_mutex_lock(&sim->log_mutex);
    printf("%ld %d %s\n", timestamp, coder_id, message);
    pthread_mutex_unlock(&sim->log_mutex);
}

long get_timestamp_ms(void)
{
    struct timeval tv;

    gettimeofday(&tv, NULL);
    return tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

void *monitor_routine(void *arg)
{
    t_sim *sim = (t_sim *)arg;

    while (!is_simulation_ended(sim))
    {
        int i = 0;
        int all_done = 1;
        long now = get_timestamp_ms();

        while (i < sim->number_of_coders)
        {
            t_coder *c = &sim->coders[i];
            t_coder_state state = coder_get_state(c);

            if (state == COMPILING)
            {
                long elapsed = now - coder_get_last_compile_start(c);
                if (elapsed >= sim->time_to_burnout)
                {
                    coder_set_state(c, BURNED_OUT);
                    log_event(sim, c->id, "burned out");
                    end_simulation(sim, c->id);
                    return NULL;
                }
            }

            if (state != BURNED_OUT && coder_get_compile_count(c) < sim->compiles_required)
                all_done = 0;

            i++;
        }

        if (all_done)
        {
            end_simulation(sim, -1);
            return NULL;
        }

        usleep(1000);
        now = get_timestamp_ms();
    }

    return NULL;
}

/*
void *monitor_routine(void *arg)
{
    t_sim *sim = (t_sim *)arg;

    while (!is_simulation_ended(sim))
    {
        int i = 0;
        int all_done = 1; // assumimos que todos acabaram

        while (i < sim->number_of_coders)
        {
            t_coder *c = &sim->coders[i];

            // burnout
            if (c->state == COMPILING)
            {
                long now = get_timestamp_ms();
                long elapsed = now - c->last_compile_start;

                if (elapsed >= sim->time_to_burnout)
                {
                    c->state = BURNED_OUT;
                    end_simulation(sim, c->id);
                    return NULL;
                }
            }

            // se algum coder ainda não terminou, então não acabou
            if (c->compile_count < sim->compiles_required &&
                c->state != BURNED_OUT)
            {
                all_done = 0;
            }

            i++;
        }

        // se todos terminaram → fim da simulação
        if (all_done)
        {
            end_simulation(sim, -1);
            return NULL;
        }

        usleep(1000);
    }

    return NULL;
}
*/