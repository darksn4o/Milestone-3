/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   time.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:19 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:20 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

long get_timestamp_ms(void)
{
	struct timeval tv;

	gettimeofday(&tv, NULL);
	return tv.tv_sec * 1000 + tv.tv_usec / 1000;
}

long coder_get_last_compile_start(t_coder *coder)
{
	long value;

	pthread_mutex_lock(&coder->sim->state_mutex);
	value = coder->last_compile_start;
	pthread_mutex_unlock(&coder->sim->state_mutex);
	return (value);
}

void coder_set_last_compile_start(t_coder *coder, long value)
{
	pthread_mutex_lock(&coder->sim->state_mutex);
	coder->last_compile_start = value;
	pthread_mutex_unlock(&coder->sim->state_mutex);
}

long coder_deadline(t_coder *coder)
{
	long start;
	long deadline;

	/* Before the first compile the deadline starts at simulation start. */
	start = coder_get_last_compile_start(coder);
	if (start == 0)
		start = coder->sim->start_time;
	deadline = start + coder->sim->time_to_burnout;
	return deadline;
}
