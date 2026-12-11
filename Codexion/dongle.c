/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   dongle.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:21:01 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 22:54:58 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

static void	log_event(t_sim *sim, int coder_id, const char *message)
{
	pthread_mutex_lock(&sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - sim->start_time, coder_id,
		message);
	fflush(stdout);
	pthread_mutex_unlock(&sim->log_mutex);
}

static void	give_dongle(t_sim *sim, t_dongle *d, t_coder *coder)
{
	d->owner = coder->id;
	log_event(sim, coder->id, "has taken a dongle");
}

static int	wait_in_queue(t_sim *sim, t_dongle *d, t_coder *coder)
{
	int	taken;
	int	already_queued;

	already_queued = 0;
	for (int j = 0; j < d->queue->size && !already_queued; j++)
		if (d->queue->coders[j] == coder)
			already_queued = 1;
	if (!already_queued)
		heap_push(d->queue, coder);
	taken = 0;
	while (!taken && !sim->simulation_end)
	{
		if (d->owner == -1 && get_timestamp_ms() >= d->cooldown_until
			&& heap_peek(d->queue) == coder)
		{
			taken = 1;
			break ;
		}
		pthread_mutex_unlock(&d->mutex);
		usleep(10000); /* 10 ms */
		pthread_mutex_lock(&d->mutex);
	}
	if (taken)
		heap_pop(d->queue);
	else
	{
		heap_remove(d->queue, coder);
	}
	return (taken);
}

int	request_dongle(t_coder *coder, int dongle_id)
{
	t_sim		*sim;
	t_dongle	*d;
	int			taken;

	sim = coder->sim;
	d = &sim->dongles[dongle_id - 1];
	if (sim->simulation_end)
		return (0);
	pthread_mutex_lock(&d->mutex);
	if (sim->simulation_end)
	{
		pthread_mutex_unlock(&d->mutex);
		return (0);
	}
	coder->request_time = get_timestamp_ms();
	if (d->owner == coder->id)
	{
		log_event(sim, coder->id, "has taken a dongle");
		pthread_mutex_unlock(&d->mutex);
		return (1);
	}
	if (d->owner == -1 && coder->request_time >= d->cooldown_until
		&& heap_peek(d->queue) == NULL)

	else

	{
		if (coder->first_dongle != -1 && coder->first_dongle != dongle_id)
			taken = 0;
		else
			taken = wait_in_queue(sim, d, coder);
	}
	if (taken)
		give_dongle(sim, d, coder);
	pthread_mutex_unlock(&d->mutex);
	return (taken);
}

void	release_dongle(t_coder *coder, int dongle_id)
{
	t_sim		*sim;
	t_dongle	*d;
	long		now;

	sim = coder->sim;
	d = &sim->dongles[dongle_id - 1];
	pthread_mutex_lock(&d->mutex);
	now = get_timestamp_ms();
	d->owner = -1;
	d->cooldown_until = now + sim->cooldown;
	pthread_cond_broadcast(&d->cond);
	pthread_mutex_unlock(&d->mutex);
}
