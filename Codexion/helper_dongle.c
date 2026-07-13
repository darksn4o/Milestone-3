# include "codexion_header.h"

int request_dongle(t_coder *coder, int dongle_id)
{
    t_dongle *d = &coder->sim->dongles[dongle_id];

    if (!d->queue)
        return (0);

    pthread_mutex_lock(&d->mutex);

    if (coder->sim->scheduler == FIFO)
        heap_push_fifo(d->queue, coder);
    else
        heap_push_edf(d->queue, coder);


    while (d->queue->size > 0 && d->queue->coders[0] != coder &&
        !is_simulation_ended(coder->sim))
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

    pthread_mutex_lock(&coder->sim->log_mutex);
    printf("%ld %d has taken a dongle\n", get_time_in_ms(coder->sim) - coder->sim->start_time, coder->id + 1);
    pthread_mutex_unlock(&coder->sim->log_mutex);

    pthread_mutex_unlock(&d->mutex);
    return 1;
}


void release_dongle(t_coder *coder, int dongle_id)
{
    t_dongle *d = &coder->sim->dongles[dongle_id];

    pthread_mutex_lock(&d->mutex);

    d->owner = -1;

    // cooldown
    long now = get_time_in_ms(coder->sim);
    d->last_release_time = now;
    d->cooldown_until = now + coder->sim->cooldown;

    // remover da fila
    if (d->queue && d->queue->size > 0)
    {
        if (coder->sim->scheduler == FIFO)
        heap_pop_fifo(d->queue);
        else
        heap_pop_edf(d->queue);
    }

    // acordar todos
    pthread_cond_broadcast(&d->cond);

    pthread_mutex_unlock(&d->mutex);
}

