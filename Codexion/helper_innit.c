# include "codexion_header.h"

void init_flags(t_sim *sim)
{
    sim->coders = NULL;
    sim->dongles = NULL;
    sim->simulation_end = 0;
    sim->burned_out_coder = -1;
    sim->completed_coders = 0;
    sim->initialized_dongles = 0;
}

void init_mutexes(t_sim *sim)
{
    pthread_mutex_init(&sim->log_mutex, NULL);
    pthread_mutex_init(&sim->end_mutex, NULL);
}

void init_start_time(t_sim *sim)
{
    struct timespec ts;

    clock_gettime(CLOCK_MONOTONIC, &ts);
    sim->start_time = ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

void init_coders(t_sim *sim)
{
    for (int i = 0; i < sim->number_of_coders; i++)
    {
        sim->coders[i].id = i;
        sim->coders[i].compile_count = 0;
        sim->coders[i].counted_completion = 0;
        sim->coders[i].last_compile_start = sim->start_time;
        sim->coders[i].state = WAITING;
        sim->coders[i].sim = sim;
    }
}

int init_dongles(t_sim *sim)
{
    for (int i = 0; i < sim->number_of_coders; i++)
    {
        sim->dongles[i].id = i;
        sim->dongles[i].owner = -1;
        sim->dongles[i].last_release_time = sim->start_time;
        sim->dongles[i].cooldown_until = sim->start_time;

        pthread_mutex_init(&sim->dongles[i].mutex, NULL);
        pthread_cond_init(&sim->dongles[i].cond, NULL);

        sim->dongles[i].queue = heap_create(sim->number_of_coders);
        sim->initialized_dongles = i + 1;
        if (!sim->dongles[i].queue)
            return (0);
    }
    return (1);
}

void destroy_simulation(t_sim *sim)
{
    int i;

    if (!sim)
        return;
    if (sim->dongles)
    {
        i = 0;
        while (i < sim->initialized_dongles)
        {
            pthread_cond_destroy(&sim->dongles[i].cond);
            pthread_mutex_destroy(&sim->dongles[i].mutex);
            if (sim->dongles[i].queue)
            {
                free(sim->dongles[i].queue->coders);
                free(sim->dongles[i].queue);
            }
            i++;
        }
        free(sim->dongles);
        sim->dongles = NULL;
    }
    if (sim->coders)
    {
        free(sim->coders);
        sim->coders = NULL;
    }
    pthread_mutex_destroy(&sim->log_mutex);
    pthread_mutex_destroy(&sim->end_mutex);
}

int init_simulation(t_sim *sim, int ac, char **av)
{
    if (!parse_args(sim, ac, av))
        return (0);

    init_flags(sim);
    init_mutexes(sim);
    init_start_time(sim);

    if (!alloc_coders(sim))
    {
        destroy_simulation(sim);
        return (0);
    }
    if (!alloc_dongles(sim))
    {
        destroy_simulation(sim);
        return (0);
    }

    init_coders(sim);
    if (!init_dongles(sim))
    {
        destroy_simulation(sim);
        return (0);
    }
    return (1);
}
