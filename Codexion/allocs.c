# include "codexion_header.h"

int alloc_coders(t_sim *sim)
{
    int i;

    sim->coders = malloc(sizeof(t_coder) * sim->number_of_coders);
    if (!sim->coders)
        return 0;

    i = 0;
    while (i < sim->number_of_coders)
    {
        sim->coders[i].id = i + 1;
        sim->coders[i].compile_count = 0;
        sim->coders[i].last_compile_start = 0;
        sim->coders[i].state = WAITING;
        sim->coders[i].sim = sim;
        sim->coders[i].first_dongle = -1;
        sim->coders[i].second_dongle = -1;
        i++;
    }
    return 1;
}

int alloc_dongles(t_sim *sim)
{
    int i;

    sim->dongles = malloc(sizeof(t_dongle) * sim->number_of_coders);
    if (!sim->dongles)
        return 0;

    i = 0;
    while (i < sim->number_of_coders)
    {
        sim->dongles[i].id = i + 1;
        sim->dongles[i].owner = -1;
        sim->dongles[i].cooldown_until = 0;
        pthread_mutex_init(&sim->dongles[i].mutex, NULL);
        pthread_cond_init(&sim->dongles[i].cond, NULL);
        i++;
    }
    return 1;
}
