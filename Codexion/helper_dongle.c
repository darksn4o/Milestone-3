# include "codexion_header.h"

int request_dongle(t_coder *coder)
{
    t_dongle *d = &coder->sim->dongles[coder->id];

    pthread_mutex_lock(&d->mutex);

    // colocar na fila
    heap_push_fifo(d->queue, coder);

    // esperar até ser o primeiro da fila
    while (d->queue->coders[0] != coder && !is_simulation_ended(coder->sim))
    {
        pthread_cond_wait(&d->cond, &d->mutex);
    }

    // se simulação terminou
    if (is_simulation_ended(coder->sim))
    {
        pthread_mutex_unlock(&d->mutex);
        return 0;
    }

    // cooldown
    long now = get_time_in_ms(coder->sim);
    while (now < d->cooldown_until && !is_simulation_ended(coder->sim))
    {
        pthread_cond_wait(&d->cond, &d->mutex);
        now = get_time_in_ms(coder->sim);
    }

    // atribuir dongle
    d->owner = coder->id;

    pthread_mutex_unlock(&d->mutex);
    return 1;
}


void release_dongle(t_coder *coder)
{
    t_dongle *d = &coder->sim->dongles[coder->id];

    pthread_mutex_lock(&d->mutex);

    d->owner = -1;

    // cooldown
    long now = get_time_in_ms(coder->sim);
    d->last_release_time = now;
    d->cooldown_until = now + coder->sim->cooldown;

    // remover da fila
    heap_pop_fifo(d->queue);

    // acordar todos
    pthread_cond_broadcast(&d->cond);

    pthread_mutex_unlock(&d->mutex);
}

