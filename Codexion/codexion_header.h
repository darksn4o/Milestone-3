#ifndef CODEXION_HEADER_H
# define CODEXION_HEADER_H

# include <unistd.h>
# include <limits.h>
# include <stdlib.h>
# include <stdio.h>
# include <pthread.h>
# include <sys/time.h>
# include <string.h>

typedef struct s_sim t_sim;
typedef struct s_dongle t_dongle;
typedef struct s_coder t_coder;
typedef struct s_args t_args;
typedef struct s_heap t_heap;

typedef enum e_scheduler
{
    FIFO,
    EDF
} t_scheduler;

typedef enum e_coder_state
{
    WAITING,
    COMPILING,
    DEBUGGING,
    REFACTORING,
    BURNED_OUT
} t_coder_state;

typedef struct s_dongle
{
    int id;
    pthread_cond_t cond;
    pthread_mutex_t mutex;
    int owner;
    long cooldown_until;
} t_dongle;

typedef struct s_coder
{
    int id;
    int compile_count;
    long last_compile_start;
    t_coder_state state;
    pthread_t thread;
    t_sim *sim;
    int first_dongle;
    int second_dongle;
} t_coder;

typedef struct s_args
{
    int number_of_coders;
    long time_to_burnout;
    long time_to_compile;
    long time_to_debug;
    long time_to_refactor;
    int compiles_required;
    long cooldown;
    t_scheduler scheduler;
} t_args;

typedef struct s_heap
{
    t_coder **coders;
    int size;
    int capacity;
} t_heap;

typedef struct s_sim
{
    int number_of_coders;
    long time_to_burnout;
    long time_to_compile;
    long time_to_debug;
    long time_to_refactor;
    int compiles_required;
    long cooldown;
    t_scheduler scheduler;
    long start_time;
    int burned_out_coder;
    pthread_t monitor;
    pthread_mutex_t log_mutex;
    pthread_mutex_t end_mutex;
    pthread_mutex_t state_mutex;
    int simulation_end;
    t_dongle *dongles;
    t_coder *coders;
} t_sim;

long get_timestamp_ms(void);
t_coder_state coder_get_state(t_coder *coder);
void coder_set_state(t_coder *coder, t_coder_state state);
int coder_get_compile_count(t_coder *coder);
void coder_inc_compile_count(t_coder *coder);
long coder_get_last_compile_start(t_coder *coder);
void coder_set_last_compile_start(t_coder *coder, long value);

int parse_args(t_sim *sim, int ac, char **av);
int alloc_coders(t_sim *sim);
int alloc_dongles(t_sim *sim);
void init_flags(t_sim *sim);
void init_mutexes(t_sim *sim);
void init_coders(t_sim *sim);
void init_dongles(t_sim *sim);
int init_simulation(t_sim *sim, int ac, char **av);
void *coder_routine(void *arg);
int start_coders(t_sim *sim);
int is_simulation_ended(t_sim *sim);
int end_simulation(t_sim *sim, int burned_out_id);
void *monitor_routine(void *arg);
int request_dongle(t_coder *coder, int dongle_id);
void release_dongle(t_coder *coder, int dongle_id);
t_heap *heap_create(int capacity);
void heap_push(t_heap *h, t_coder *c);
t_coder *heap_pop(t_heap *h);

#endif
