/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   innits.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:04 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:05 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

void init_flags(t_sim *sim)
{
	struct timeval tv;

	sim->simulation_end = 0;
	sim->burned_out_coder = -1;
	gettimeofday(&tv, NULL);
	sim->start_time = tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

void init_mutexes(t_sim *sim)
{
	pthread_mutex_init(&sim->log_mutex, NULL);
	pthread_mutex_init(&sim->end_mutex, NULL);
	pthread_mutex_init(&sim->state_mutex, NULL);
}

void init_coders(t_sim *sim)
{
	int i;
	t_coder *c;

	i = 0;
	while (i < sim->number_of_coders)
	{
		c = &sim->coders[i];
		c->id = i + 1;
		c->compile_count = 0;
		c->last_compile_start = 0;
		c->request_time = 0;
		c->state = WAITING;
		c->sim = sim;
		c->first_dongle = -1;
		c->second_dongle = -1;
		i++;
	}
}

void init_dongles(t_sim *sim)
{
	int i;
	t_dongle *d;

	i = 0;
	while (i < sim->number_of_coders)
	{
		d = &sim->dongles[i];
		d->id = i + 1;
		d->owner = -1;
		d->cooldown_until = 0;
		i++;
	}
}

int init_simulation(t_sim *sim, int ac, char **av)
{
	sim->coders = NULL;
	sim->dongles = NULL;
	if (!parse_args(sim, ac, av))
		return 0;
	/* mutexes must exist before a failure cleanup can destroy them */
	init_mutexes(sim);
	if (!alloc_coders(sim))
	{
		cleanup_simulation(sim);
		return 0;
	}
	if (!alloc_dongles(sim))
	{
		cleanup_simulation(sim);
		return 0;
	}
	init_flags(sim);
	init_coders(sim);
	init_dongles(sim);
	return 1;
}
