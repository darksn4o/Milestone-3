/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   monitor.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:07 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:08 by gnogueir         ###   ########.fr       */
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

/* 1: burned out, 0: still active, -1: already finished. */
static int check_coder(t_sim *sim, t_coder *coder)
{
	if (coder_get_state(coder) == BURNED_OUT)
		return -1;
	if (coder_get_compile_count(coder) >= sim->compiles_required)
		return -1;
	/* Deadline covers waiting, debugging and refactoring too. */
	if (get_timestamp_ms() < coder_deadline(coder))
		return 0;
	coder_set_state(coder, BURNED_OUT);
	log_event(sim, coder->id, "burned out");
	end_simulation(sim, coder->id);
	return 1;
}

void *monitor_routine(void *arg)
{
	t_sim *sim;
	int i;
	int all_done;
	int result;
	sim = (t_sim *)arg;
	while (!is_simulation_ended(sim))
	{
		i = 0;
		all_done = 1;
		while (i < sim->number_of_coders)
		{
			result = check_coder(sim, &sim->coders[i]);
			if (result == 1)
				return NULL;
			if (result == 0)
				all_done = 0;
			i++;
		}
		if (all_done)
		{
			end_simulation(sim, -1);
			return NULL;
		}
		usleep(1000);
	}
	return NULL;
}
