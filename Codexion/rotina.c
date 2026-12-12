/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   rotina.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:11 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 22:52:36 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

static int	pick_dongles(t_coder *coder)
{
	t_sim	*sim;

	sim = coder->sim;
	if (coder->id % 2 == 0)
	{
		coder->first_dongle = coder->id;
		coder->second_dongle = coder->id - 1;
	}
	else
	{
		if (coder->id == 1)
			coder->first_dongle = sim->number_of_coders;
		else
			coder->first_dongle = coder->id - 1;
		coder->second_dongle = coder->id;
	}
	return (1);
}

static int	fail_compile(t_coder *coder)
{
	release_dongle(coder, coder->first_dongle);
	release_dongle(coder, coder->second_dongle);
	coder->first_dongle = -1;
	coder->second_dongle = -1;
	return (0);
}

static int	acquire_and_compile(t_coder *coder)
{
	if (!request_dongle(coder, coder->first_dongle) || !request_dongle(coder,
			coder->second_dongle))
		return (fail_compile(coder));
	if (!coder_set_state_if_active(coder, COMPILING))
		return (fail_compile(coder));
	coder_set_last_compile_start(coder, get_timestamp_ms());
	pthread_mutex_lock(&coder->sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - coder->sim->start_time,
		coder->id, "is compiling");
	fflush(stdout);
	pthread_mutex_unlock(&coder->sim->log_mutex);
	usleep(coder->sim->time_to_compile * 1000);
	coder_inc_compile_count(coder);
	release_dongle(coder, coder->first_dongle);
	release_dongle(coder, coder->second_dongle);
	coder->first_dongle = -1;
	coder->second_dongle = -1;
	return (1);
}

static int	debug_and_refactor(t_coder *coder)
{
	if (!coder_set_state_if_active(coder, DEBUGGING))
		return (0);
	pthread_mutex_lock(&coder->sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - coder->sim->start_time,
		coder->id, "is debugging");
	fflush(stdout);
	pthread_mutex_unlock(&coder->sim->log_mutex);
	usleep(coder->sim->time_to_debug * 1000);
	if (!coder_set_state_if_active(coder, REFACTORING))
		return (0);
	pthread_mutex_lock(&coder->sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - coder->sim->start_time,
		coder->id, "is refactoring");
	fflush(stdout);
	pthread_mutex_unlock(&coder->sim->log_mutex);
	usleep(coder->sim->time_to_refactor * 1000);
	return (1);
}

void	*coder_routine(void *arg)
{
	t_coder	*coder;

	coder = (t_coder *)arg;
	while (!is_simulation_ended(coder->sim)
		&& coder_get_state(coder) != BURNED_OUT)
	{
		if (!coder_set_state_if_active(coder, WAITING))
			break ;
		pick_dongles(coder);
		if (!acquire_and_compile(coder))
		{
			usleep(20000);
			continue ;
		}
		if (!debug_and_refactor(coder))
			break ;
		if (!coder_set_state_if_active(coder, WAITING))
			break ;
		if (coder_get_compile_count(coder) >= coder->sim->compiles_required)
			break ;
	}
	coder_set_state_if_active(coder, WAITING);
	return (NULL);
}
