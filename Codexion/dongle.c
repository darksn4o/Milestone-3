# include "codexion_header.h"

static void log_event(t_sim *sim, int coder_id, const char *message)
{
    pthread_mutex_lock(&sim->log_mutex);
    printf("%ld %d %s\n", get_timestamp_ms() - sim->start_time,
        coder_id, message);
    pthread_mutex_unlock(&sim->log_mutex);
}

static void give_dongle(t_sim *sim, t_dongle *d, t_coder *coder)
{
    d->owner = coder->id;
    log_event(sim, coder->id, "has taken a dongle");
}

static int wait_in_queue(t_sim *sim, t_dongle *d, t_coder *coder)
{
    struct timespec ts;
    long ms;
    int taken;

    heap_push(d->queue, coder); /* request is queued only once */
    taken = 0;
    while (!taken && !is_simulation_ended(sim))
    {
        /* Only the head waiter needs to wake when the cooldown ends. */
        ms = coder_deadline(coder);
        if (heap_peek(d->queue) == coder && d->owner == -1
            && d->cooldown_until < ms)
            ms = d->cooldown_until + 1;
        ts.tv_sec = ms / 1000;
        ts.tv_nsec = (ms % 1000) * 1000000;
        if (d->owner == -1 && get_timestamp_ms() >= d->cooldown_until
            && heap_peek(d->queue) == coder)
            taken = 1;
        else if (pthread_cond_timedwait(&d->cond, &d->mutex, &ts) != 0)
            break ; /* deadline reached: never wait forever */
    }
    if (taken)
        heap_pop(d->queue);
    else
    {
        /* Leave no stale entry behind when giving up. */
        heap_remove(d->queue, coder);
        pthread_cond_broadcast(&d->cond);
    }
    return taken;
}

int request_dongle(t_coder *coder, int dongle_id)
{
    t_sim *sim;
    t_dongle *d;
    int taken;

    sim = coder->sim;
    d = &sim->dongles[dongle_id - 1];
    pthread_mutex_lock(&d->mutex);
    if (is_simulation_ended(sim))
    {
        pthread_mutex_unlock(&d->mutex);
        return 0;
    }
    coder->request_time = get_timestamp_ms();
    /* With one coder there is one dongle: it serves as both hands. */
    if (d->owner == coder->id)
    {
        log_event(sim, coder->id, "has taken a dongle");
        pthread_mutex_unlock(&d->mutex);
        return 1;
    }
    if (d->owner == -1 && coder->request_time >= d->cooldown_until
        && heap_peek(d->queue) == NULL)
        taken = 1; /* free dongle and no older request waiting */
    else
        taken = wait_in_queue(sim, d, coder);
    if (taken)
        give_dongle(sim, d, coder);
    pthread_mutex_unlock(&d->mutex);
    return taken;
}

void release_dongle(t_coder *coder, int dongle_id)
{
    t_sim *sim;
    t_dongle *d;
    long now;

    sim = coder->sim;
    d = &sim->dongles[dongle_id - 1];
    pthread_mutex_lock(&d->mutex);
    now = get_timestamp_ms();
    d->owner = -1;
    /* Cooldown starts now; wake everyone so the heap re-arbitrates. */
    d->cooldown_until = now + sim->cooldown;
    pthread_cond_broadcast(&d->cond);
    pthread_mutex_unlock(&d->mutex);
}
