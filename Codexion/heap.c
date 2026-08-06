# include "codexion_header.h"

static int parent(int i) 
{ 
    return (i - 1) / 2; 
}

static int left(int i)   
{ 
    return (2 * i + 1);
}

static int right(int i)  
{ 
    return (2 * i + 2); 
}

static long coder_deadline(t_coder *c)
{
    t_sim *sim = c->sim;
    return c->last_compile_start + sim->time_to_burnout;
}

t_heap *heap_create(int capacity)
{
    t_heap *h = malloc(sizeof(t_heap));
    if (!h)
        return NULL;

    h->coders = malloc(sizeof(t_coder *) * capacity);
    if (!h->coders)
    {
        free(h);
        return NULL;
    }

    h->size = 0;
    h->capacity = capacity;
    return h;
}

void heap_push(t_heap *h, t_coder *c)
{
    if (h->size >= h->capacity)
        return;

    int i = h->size;
    h->coders[i] = c;
    h->size++;

    while (i != 0 && coder_deadline(h->coders[i]) < coder_deadline(h->coders[parent(i)]))
    {
        t_coder *tmp = h->coders[i];
        h->coders[i] = h->coders[parent(i)];
        h->coders[parent(i)] = tmp;

        i = parent(i);
    }
}

t_coder *heap_pop(t_heap *h)
{
    if (h->size == 0)
        return NULL;

    t_coder *root = h->coders[0];

    h->coders[0] = h->coders[h->size - 1];
    h->size--;

    int i = 0;

    while (1)
    {
        int l = left(i);
        int r = right(i);
        int smallest = i;

        if (l < h->size && coder_deadline(h->coders[l]) < coder_deadline(h->coders[smallest]))
            smallest = l;

        if (r < h->size && coder_deadline(h->coders[r]) < coder_deadline(h->coders[smallest]))
            smallest = r;

        if (smallest == i)
            break;

        t_coder *tmp = h->coders[i];
        h->coders[i] = h->coders[smallest];
        h->coders[smallest] = tmp;

        i = smallest;
    }

    return root;
}
