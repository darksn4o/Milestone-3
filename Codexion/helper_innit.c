# include "codexion_header.h"

void init_flags(t_sim *sim)
{
    sim->simulation_end = 0;
    sim->burned_out_coder = -1;
}

void init_mutexes(t_sim *sim)
{
    pthread_mutex_init(&sim->log_mutex, NULL);
    pthread_mutex_init(&sim->end_mutex, NULL);
}

void init_start_time(t_sim *sim)
{
    struct timeval tv;

    gettimeofday(&tv, NULL);
    sim->start_time = tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

void init_coders(t_sim *sim)
{
    for (int i = 0; i < sim->number_of_coders; i++)
    {
        sim->coders[i].id = i;
        sim->coders[i].compile_count = 0;
        sim->coders[i].last_compile_start = sim->start_time;
        sim->coders[i].state = WAITING;
        sim->coders[i].sim = sim;
    }
}

void init_dongles(t_sim *sim)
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

    }
}

int init_simulation(t_sim *sim, int ac, char **av)
{
    if (!parse_args(sim, ac, av))
        return (0);

    init_flags(sim);
    init_mutexes(sim);
    init_start_time(sim);

    if (!alloc_coders(sim))
        return (0);
    if (!alloc_dongles(sim))
        return (0);

    init_coders(sim);
    init_dongles(sim);
    return (1);
}
