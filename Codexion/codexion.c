# include "codexion_header.h"

#include "codexion_header.h"

int main(int ac, char **av)
{
    t_sim sim;

    if (!init_simulation(&sim, ac, av))
    {
        printf("Erro: falha ao iniciar a simulação.\n");
        return 1;
    }

    printf("🚀 Iniciando simulação Codexion com %d coders...\n", sim.number_of_coders);

    if (!start_coders(&sim))
    {
        printf("Erro: falha ao iniciar as threads dos coders.\n");
        return 1;
    }

    pthread_mutex_lock(&sim.end_mutex);
    if (sim.burned_out_coder != -1)
        printf("🔥 Coder %d entrou em burnout!\n", sim.burned_out_coder);
    else
        printf("✨ Todos os coders completaram %d compilações com sucesso!\n", sim.compiles_required);
    pthread_mutex_unlock(&sim.end_mutex);

    printf("🏁 Simulação terminada.\n");
    return 0;
}
