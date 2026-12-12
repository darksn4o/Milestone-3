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

static int	wait_in_queue(t_sim *sim, t_dongle *d, t_coder *coder)
{
	int	j;

	j = 0;
	while (j < d->queue->size && d->queue->coders[j] != coder)
		j++;
	if (j == d->queue->size)
		heap_push(d->queue, coder);
	while (!sim->simulation_end)
	{
		if (d->owner == -1 && get_timestamp_ms() >= d->cooldown_until
			&& heap_peek(d->queue) == coder)
		{
			heap_pop(d->queue);
			return (1);
		}
		pthread_mutex_unlock(&d->mutex);
		usleep(10000);
		pthread_mutex_lock(&d->mutex);
	}
	heap_remove(d->queue, coder);
	return (0);
}

static int	unlock_and_return(t_dongle *d, int value)
{
	pthread_mutex_unlock(&d->mutex);
	return (value);
}

int	request_dongle(t_coder *coder, int dongle_id)
{
	t_sim		*sim;
	t_dongle	*d;
	int			taken;

	sim = coder->sim;
	d = &sim->dongles[dongle_id - 1];
	taken = 0;
	pthread_mutex_lock(&d->mutex);
	if (!sim->simulation_end)
	{
		coder->request_time = get_timestamp_ms();
		if (d->owner == coder->id)
			return (unlock_and_return(d, 0));
		if (d->owner == -1 && coder->request_time >= d->cooldown_until
			&& heap_peek(d->queue) == NULL)
			taken = 1;
		else if (coder->first_dongle == -1 || coder->first_dongle == dongle_id)
			taken = wait_in_queue(sim, d, coder);
		if (taken)
			d->owner = coder->id;
		if (taken)
			log_event(sim, coder->id, "has taken a dongle");
	}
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
