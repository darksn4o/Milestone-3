# include "codexion_header.h"

long get_deadline(t_coder *coder)
{
    return coder->last_compile_start + coder->sim->time_to_burnout;
}

static int edf_is_before(t_coder *left, t_coder *right)
{
    long left_deadline;
    long right_deadline;

    left_deadline = get_deadline(left);
    right_deadline = get_deadline(right);
    if (left_deadline != right_deadline)
        return (left_deadline < right_deadline);
    return (left->id < right->id);
}


void heap_push_edf(t_heap *h, t_coder *coder)
{
    if (h->size >= h->capacity)
        return;

    int i = h->size;
    h->coders[i] = coder;
    h->size++;

    // bubble up
    while (i > 0)
    {
        int parent = (i - 1) / 2;

        if (edf_is_before(h->coders[i], h->coders[parent]))
        {
            t_coder *tmp = h->coders[i];
            h->coders[i] = h->coders[parent];
            h->coders[parent] = tmp;
            i = parent;
        }
        else
            break;
    }
}

t_coder *heap_pop_edf(t_heap *h)
{
    if (h->size == 0)
        return NULL;

    t_coder *top = h->coders[0];
    h->coders[0] = h->coders[h->size - 1];
    h->size--;

    int i = 0;

    while (1)
    {
        int left = 2 * i + 1;
        int right = 2 * i + 2;
        int smallest = i;

        if (left < h->size &&
            edf_is_before(h->coders[left], h->coders[smallest]))
            smallest = left;

        if (right < h->size &&
            edf_is_before(h->coders[right], h->coders[smallest]))
            smallest = right;

        if (smallest != i)
        {
            t_coder *tmp = h->coders[i];
            h->coders[i] = h->coders[smallest];
            h->coders[smallest] = tmp;
            i = smallest;
        }
        else
            break;
    }

    return top;
}
