/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   state.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:23:16 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:23:17 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

# include "codexion_header.h"

t_coder_state coder_get_state(t_coder *coder)
{
	t_coder_state state;

	pthread_mutex_lock(&coder->sim->state_mutex);
	state = coder->state;
	pthread_mutex_unlock(&coder->sim->state_mutex);
	return state;
}

void coder_set_state(t_coder *coder, t_coder_state state)
{
	pthread_mutex_lock(&coder->sim->state_mutex);
	coder->state = state;
	pthread_mutex_unlock(&coder->sim->state_mutex);
}

/* Check and write under one lock: the monitor cannot burn us out in between. */
int coder_set_state_if_active(t_coder *coder, t_coder_state state)
{
	int ok;

	pthread_mutex_lock(&coder->sim->state_mutex);
	ok = (coder->state != BURNED_OUT);
	if (ok)
		coder->state = state;
	pthread_mutex_unlock(&coder->sim->state_mutex);
	return ok;
}

int coder_get_compile_count(t_coder *coder)
{
	int count;

	pthread_mutex_lock(&coder->sim->state_mutex);
	count = coder->compile_count;
	pthread_mutex_unlock(&coder->sim->state_mutex);
	return count;
}

void coder_inc_compile_count(t_coder *coder)
{
	pthread_mutex_lock(&coder->sim->state_mutex);
	coder->compile_count++;
	pthread_mutex_unlock(&coder->sim->state_mutex);
}
