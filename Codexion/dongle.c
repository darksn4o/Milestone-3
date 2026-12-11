/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   dongle.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:21:01 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:21:38 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

static	void log_event(t_sim *sim, int coder_id, const char *message)
{
	pthread_mutex_lock(&sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - sim->start_time,
		coder_id, message);
	fflush(stdout);
	pthread_mutex_unlock(&sim->log_mutex);
}

static void give_dongle(t_sim *sim, t_dongle *d, t_coder *coder)
{
	d->owner = coder->id;
	log_event(sim, coder->id, "has taken a dongle");
}

static int wait_in_queue(t_sim *sim, t_dongle *d, t_coder *coder)
{
	int taken;

	/* Only queue the request once: repeated calls (from the retry loop in
	   acquire_and_compile) must not add duplicate entries, otherwise coders
	   keep jumping ahead of each other and nobody ever becomes head of queue. */
	int already_queued = 0;
	for (int j = 0; j < d->queue->size && !already_queued; j++)
		if (d->queue->coders[j] == coder)
			already_queued = 1;
	if (!already_queued)
		heap_push(d->queue, coder);
	taken = 0;
	while (!taken && !is_simulation_ended(sim))
	{
		if (d->owner == -1 && get_timestamp_ms() >= d->cooldown_until
			&& heap_peek(d->queue) == coder)
		{
			taken = 1;
			break;
		}
		/* Poll with a short timed wait: wakes up periodically to re-check
		   whether the dongle is free and the cooldown has ended, and is also
		   woken immediately by any broadcast (dongle released / simulation end). */
		struct timespec ts;
		ts.tv_sec = 0;
		ts.tv_nsec = 10000000L; /* 10 ms */
		pthread_cond_timedwait(&d->cond, &d->mutex, &ts);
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
	{
		/* Never block while holding another dongle: that would cause a
		   deadlock (we hold one and wait for another that may never come).
		   Back off and let acquire_and_compile release what we already have. */
		if (coder->first_dongle != -1 && coder->first_dongle != dongle_id)
			taken = 0;
		else
			taken = wait_in_queue(sim, d, coder);
	}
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
