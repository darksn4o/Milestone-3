# include "codexion_header.h"

int request_dongle(t_coder *coder)
{
    int id;
    id = coder->id;
    t_dongle  *dongle = &coder->sim->dongles[id];

    pthread_mutex_lock(&dongle->mutex);

    // se o dongle nao esta disponivel, espera ate que ele fique disponivel ou a simulacao termine
    while (get_time_in_ms(coder->sim) < dongle->cooldown_until
            && !is_simulation_ended(coder->sim))
    {
        pthread_cond_wait(&dongle->cond, &dongle->mutex);
    }

    // se a simulacao terminou sai
    if (is_simulation_ended(coder->sim))
    {
        pthread_mutex_unlock(&dongle->mutex);
        return 0;
    }

    // atribuir dongle
    dongle->owner = coder->id;

    pthread_mutex_unlock(&dongle->mutex);
    return 1;
}

void release_dongle(t_coder *coder)
{
    int id;
    id = coder->id;
    t_dongle  *dongle = &coder->sim->dongles[id];

    pthread_mutex_lock(&dongle->mutex);
    dongle->owner = -1;
    dongle->last_release_time = get_time_in_ms(coder->sim);

    // cooldown de 100ms 
    dongle->cooldown_until = dongle->last_release_time + coder->sim->cooldown;

    pthread_cond_broadcast(&dongle->cond);
    pthread_mutex_unlock(&dongle->mutex);
}
