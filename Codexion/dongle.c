# include "codexion_header.h"


int request_dongle(t_coder *coder)
{
    t_sim *sim = coder->sim;
    t_dongle *d = &sim->dongles[coder->id];

    pthread_mutex_lock(&d->mutex);

    if (is_simulation_ended(sim))
    {
        pthread_mutex_unlock(&d->mutex);
        return 0;
    }

    d->owner = coder->id;

    pthread_mutex_unlock(&d->mutex);
    return 1;
}


void release_dongle(t_coder *coder)
{
    t_sim *sim = coder->sim;
    t_dongle *d = &sim->dongles[coder->id];

    pthread_mutex_lock(&d->mutex);

    d->owner = -1;

    pthread_mutex_unlock(&d->mutex);
}
