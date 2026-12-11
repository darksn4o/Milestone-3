/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   rotina.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:11 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:12 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

static void log_event(t_sim *sim, int coder_id, const char *message)
{
	pthread_mutex_lock(&sim->log_mutex);
	printf("%ld %d %s\n", get_timestamp_ms() - sim->start_time,
		coder_id, message);
	fflush(stdout);
	pthread_mutex_unlock(&sim->log_mutex);
}

static int pick_dongles(t_coder *coder)
{
	t_sim *sim;

	sim = coder->sim;
	if (coder->id % 2 == 0)
	{
		coder->first_dongle = coder->id;
		coder->second_dongle = coder->id - 1;
	}
	else
	{
		coder->first_dongle = (coder->id == 1) ?
			sim->number_of_coders : coder->id - 1;
		coder->second_dongle = coder->id;
	}
	return 1;
}

/* Try to take both dongles, compile, then give them back. */
static int acquire_and_compile(t_coder *coder)
{
	t_sim *sim;

	sim = coder->sim;
	if (!request_dongle(coder, coder->first_dongle) ||
		!request_dongle(coder, coder->second_dongle))
	{
		if (coder->first_dongle != -1)
			release_dongle(coder, coder->first_dongle);
		if (coder->second_dongle != -1)
			release_dongle(coder, coder->second_dongle);
		coder->first_dongle = -1;
		coder->second_dongle = -1;
		return 0;
	}
	if (!coder_set_state_if_active(coder, COMPILING))
	{
		release_dongle(coder, coder->first_dongle);
		release_dongle(coder, coder->second_dongle);
		return 0;
	}
	coder_set_last_compile_start(coder, get_timestamp_ms());
	log_event(sim, coder->id, "is compiling");
	usleep(sim->time_to_compile * 1000);
	coder_inc_compile_count(coder);
	/* Dongles go back before debugging, as the subject requires. */
	release_dongle(coder, coder->first_dongle);
	release_dongle(coder, coder->second_dongle);
	coder->first_dongle = -1;
	coder->second_dongle = -1;
	/* The monitor may have burned us out while we were compiling. */
	if (coder_get_state(coder) == BURNED_OUT)
		return 0;
	return 1;
}

int start_coders(t_sim *sim)
{
	int i;
	int ok;

	i = 0;
	while (i < sim->number_of_coders
		&& pthread_create(&sim->coders[i].thread, NULL,
			coder_routine, &sim->coders[i]) == 0)
		i++;
	ok = (i == sim->number_of_coders);
	if (ok && pthread_create(&sim->monitor, NULL,
			monitor_routine, sim) != 0)
		ok = 0;
	if (!ok)
	{
		printf("Error: failed to start threads\n");
		end_simulation(sim, -1);
	}
	/* Always join the threads that were created before failing. */
	while (i > 0)
	{
		i--;
		pthread_join(sim->coders[i].thread, NULL);
	}
	if (ok)
		pthread_join(sim->monitor, NULL);
	return ok;
}

void *coder_routine(void *arg)
{
	t_coder *coder;
	t_sim *sim;

	coder = (t_coder *)arg;
	sim = coder->sim;
	while (!is_simulation_ended(sim) &&
		coder_get_state(coder) != BURNED_OUT)
	{
		if (!coder_set_state_if_active(coder, WAITING))
			break;
		pick_dongles(coder);
		if (!acquire_and_compile(coder))
		{
			/* Back off when dongles are contended. A longer sleep lets the
			   other coder finish its cycle and release the dongles we need,
			   preventing a livelock where both keep retrying at the same time. */
			usleep(20000);
			continue;
		}
		if (!coder_set_state_if_active(coder, DEBUGGING))
			break;
		log_event(sim, coder->id, "is debugging");
		usleep(sim->time_to_debug * 1000);
		if (!coder_set_state_if_active(coder, REFACTORING))
			break;
		log_event(sim, coder->id, "is refactoring");
		usleep(sim->time_to_refactor * 1000);
		if (!coder_set_state_if_active(coder, WAITING))
			break;
		if (coder_get_compile_count(coder) >= sim->compiles_required)
			break;
	}
	coder_set_state_if_active(coder, WAITING);
	return NULL;
}
