# Program name
NAME = codexion

# source files
SRCS = $(NAME).C \
	   time/time_to_burnout.c \
	   time/time_to_compile.c \
	   time/time_to_debug.c \
	   time/time_to_refactor.c 
OBJS = $(SRCS:.C=.o)

# Compiler and flags
CC = cc -Wall -Wextra -Werror

# remove comands
RM = rm -f

# Rules all
all: $(NAME)

# compile object files 
$(NAmE): $(OBJS)
	$(CC) $(OBJS) -o $(NAME)

# Compile files into objects
%.o: %.c
	$(CC_FLAGS) -c $< -o $@

# Rule: clean = remove temporary files (objects)
clean:
	$(RM) $(OBJS)

# Rule: fclean = remove all files (objects and program)
fclean: clean
	$(RM) $(NAME) $(OBJS)

# Rule: re = equivalent to <make fclean> and <make all>
re: fclean all

.PHONY: all clean fclean re