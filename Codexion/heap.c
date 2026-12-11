/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   heap.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: gnogueir <gnogueir@student.42lisboa.com    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/11 18:22:56 by gnogueir          #+#    #+#             */
/*   Updated: 2026/12/11 18:22:57 by gnogueir         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "codexion_header.h"

t_heap	*heap_create(int capacity)
{
	t_heap	*h;

	h = malloc(sizeof(t_heap));
	if (h == NULL)
		return (NULL);
	h->coders = malloc(sizeof(t_coder *) * capacity);
	if (h->coders == NULL)
	{
		free(h);
		return (NULL);
	}
	h->size = 0;
	h->capacity = capacity;
	return (h);
}

void	heap_push(t_heap *h, t_coder *coder)
{
	t_coder	*tmp;
	int		i;
	int		parent;

	if (h->size >= h->capacity)
		return ;
	i = h->size;
	h->coders[i] = coder;
	h->size++;
	while (i != 0)
	{
		parent = (i - 1) / 2;
		if (!coder_comes_first(h->coders[i], h->coders[parent]))
			break ;
		tmp = h->coders[i];
		h->coders[i] = h->coders[parent];
		h->coders[parent] = tmp;
		i = parent;
	}
}

t_coder	*heap_pop(t_heap *h)
{
	t_coder	*top;
	t_coder	*tmp;
	int		i;
	int		child;

	if (h->size == 0)
		return (NULL);
	top = h->coders[0];
	h->coders[0] = h->coders[h->size - 1];
	h->size--;
	i = 0;
	while (2 * i + 1 < h->size)
	{
		child = 2 * i + 1;
		if (child + 1 < h->size && coder_comes_first(h->coders[child + 1],
				h->coders[child]))
			child = child + 1;
		if (!coder_comes_first(h->coders[child], h->coders[i]))
			break ;
		tmp = h->coders[i];
		h->coders[i] = h->coders[child];
		h->coders[child] = tmp;
		i = child;
	}
	return (top);
}

t_coder	*heap_peek(t_heap *h)
{
	if (h->size == 0)
		return (NULL);
	return (h->coders[0]);
}

void	heap_destroy(t_heap *h)
{
	if (h == NULL)
		return ;
	free(h->coders);
	free(h);
}
