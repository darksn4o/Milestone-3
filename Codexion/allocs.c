/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   allocs.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 17:56:52 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:06:46 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

static void	init_one_dongle(t_dongle *d, int id)
{
	d->id = id;
	d->owner = -1;
	d->cooldown_until = 0;
	d->queue = NULL;
	pthread_mutex_init(&d->mutex, NULL);
	pthread_cond_init(&d->cond, NULL);
}

static void	destroy_dongles(t_sim *sim, int count)
{
	int	i;

	i = 0;
	while (i < count)
	{
		if (sim->dongles[i].queue)
			heap_destroy(sim->dongles[i].queue);
		pthread_cond_destroy(&sim->dongles[i].cond);
		pthread_mutex_destroy(&sim->dongles[i].mutex);
		i++;
	}
	free(sim->dongles);
	sim->dongles = NULL;
}

int	alloc_coders(t_sim *sim)
{
	int	i;

	sim->coders = malloc(sizeof(t_coder) * sim->number_of_coders);
	if (!sim->coders)
		return (0);
	i = 0;
	while (i < sim->number_of_coders)
	{
		sim->coders[i].id = i + 1;
		sim->coders[i].compile_count = 0;
		sim->coders[i].last_compile_start = 0;
		sim->coders[i].request_time = 0;
		sim->coders[i].state = WAITING;
		sim->coders[i].sim = sim;
		sim->coders[i].first_dongle = -1;
		sim->coders[i].second_dongle = -1;
		i++;
	}
	return (1);
}

int	alloc_dongles(t_sim *sim)
{
	int	i;

	sim->dongles = malloc(sizeof(t_dongle) * sim->number_of_coders);
	if (!sim->dongles)
		return (0);
	i = 0;
	while (i < sim->number_of_coders)
	{
		init_one_dongle(&sim->dongles[i], i + 1);
		sim->dongles[i].queue = heap_create(sim->number_of_coders);
		if (!sim->dongles[i].queue)
		{
			destroy_dongles(sim, i + 1);
			return (0);
		}
		i++;
	}
	return (1);
}

void	cleanup_simulation(t_sim *sim)
{
	if (sim->dongles)
		destroy_dongles(sim, sim->number_of_coders);
	if (sim->coders)
	{
		free(sim->coders);
		sim->coders = NULL;
	}
	pthread_mutex_destroy(&sim->log_mutex);
	pthread_mutex_destroy(&sim->end_mutex);
	pthread_mutex_destroy(&sim->state_mutex);
}
