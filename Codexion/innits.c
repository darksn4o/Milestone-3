# include "codexion_header.h"

void init_flags(t_sim *sim)
{
    // isto vai fazer com que o programa verifique
    // se os coders estao vivos ou se queimaram
    // onde o 0 significaar que a simulacoa ainda nao
    // acabou e o -e significa que o coder ainda nao queimou 
    sim->simulation_end = 0;
    sim->burned_out_coder = -1;

    struct timeval tv;
    gettimeofday(&tv, NULL);
    sim->start_time = tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

void init_mutexes(t_sim *sim)
{
    // Isto vai fazer com que os threads nao se
    // misturem na hora de escrever. Pois eles podem
    // escrever ao mesmo tempo, caso aconteca e erro ele
    // tem de ser apenas 1 por vez, logo temos de ter um
    // safe guard para que isso nao aconteca.
    // vai facilitar que assim faz 1 e o outro espera, e assim por diante.
    pthread_mutex_init(&sim->log_mutex, NULL);
    pthread_mutex_init(&sim->end_mutex, NULL);
}

void init_coders(t_sim *sim)
{
    int i = 0;
    
    while (i < sim->number_of_coders)
    {
        t_coder *c = &sim->coders[i];

        c->id = i;
        c->compile_count = 0;
        c->last_compile_start = 0;
        c->state = WAITING;
        c->sim = sim;
        i++;
    }
}

void init_dongles(t_sim *sim)
{
    int i = 0;
    
    while (i < sim->number_of_coders)
    {
        t_dongle *d = &sim->dongles[i];
        d->id = i;
        d->owner = -1;
        d->last_release_time = 0;
        d->cooldown_until = 0;
        pthread_mutex_init(&d->mutex, NULL);
        pthread_cond_init(&d->cond, NULL);
        d->queue = NULL; // TROCAR+_+_+_+_+_+
        i++;
    }
}

// Coracao da simulacao, onde tudo comeca
int init_simulation(t_sim *sim, int ac, char **av)
{
    if (!parse_args(sim, ac, av))
        return 0;

    if (!alloc_coders(sim))
        return 0;

    if (!alloc_dongles(sim))
        return 0;

    init_flags(sim);
    init_mutexes(sim);
    init_coders(sim);
    init_dongles(sim);

    return 1;
}
