# include "codexion_header.h"

static void log_event(t_sim *sim, int coder_id, const char *message)
{
    long timestamp;

    timestamp = get_timestamp_ms() - sim->start_time;
    pthread_mutex_lock(&sim->log_mutex);
    printf("%ld %d %s\n", timestamp, coder_id, message);
    pthread_mutex_unlock(&sim->log_mutex);
}

int request_dongle(t_coder *coder, int dongle_id)
{
    t_sim *sim = coder->sim;
    t_dongle *d = &sim->dongles[dongle_id - 1];
    long now;

    pthread_mutex_lock(&d->mutex);

    while (!is_simulation_ended(sim))
    {
        now = get_timestamp_ms();
        if (d->owner == -1 && now >= d->cooldown_until)
        {
            d->owner = coder->id;
            log_event(sim, coder->id, "has taken a dongle");
            pthread_mutex_unlock(&d->mutex);
            return 1;
        }
        pthread_cond_wait(&d->cond, &d->mutex);
    }

    pthread_mutex_unlock(&d->mutex);
    return 0;
}

void release_dongle(t_coder *coder, int dongle_id)
{
    t_sim *sim = coder->sim;
    t_dongle *d = &sim->dongles[dongle_id - 1];
    long now;

    pthread_mutex_lock(&d->mutex);
    now = get_timestamp_ms();
    d->owner = -1;
    d->cooldown_until = now + sim->cooldown;
    pthread_cond_broadcast(&d->cond);
    pthread_mutex_unlock(&d->mutex);
}
