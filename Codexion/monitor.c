# include "codexion_header.h"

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

            i++;
        }

        usleep(1000);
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