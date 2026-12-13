import { Button, Group, Modal, SegmentedControl, Stack, TextInput, Text } from '@mantine/core'
import { useForm } from '@mantine/form'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { clientsApi } from '../../api'
import { notifySuccess, useApiErrorHandler } from '../../lib/mutations'
import type { Client, ClientType } from '../../types'

interface Values {
  client_type: ClientType
  name: string
  identifier: string
  email: string
  phone: string
  address: string
}

/** Create a client (client = undefined) or edit an existing one. */
export function ClientFormModal({
  opened,
  onClose,
  client,
  onSaved,
}: {
  opened: boolean
  onClose: () => void
  client?: Client
  onSaved?: (c: Client) => void
}) {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const handleError = useApiErrorHandler()
  const isEdit = !!client

  const form = useForm<Values>({
    initialValues: {
      client_type: client?.client_type ?? 'individual',
      name: client?.name ?? '',
      identifier: client?.identifier ?? '',
      email: client?.email ?? '',
      phone: client?.phone ?? '',
      address: client?.address ?? '',
    },
    validate: {
      name: (v) => (v.trim() ? null : t('errors.required')),
      identifier: (v) => (isEdit || v.trim() ? null : t('errors.required')),
      email: (v) => (!v || /^\S+@\S+\.\S+$/.test(v) ? null : t('errors.email')),
    },
  })

  const mutation = useMutation({
    mutationFn: (v: Values) => {
      const optional = { email: v.email || null, phone: v.phone || null, address: v.address || null }
      return isEdit
        ? clientsApi.update(client.id, { name: v.name, ...optional })
        : clientsApi.create({ client_type: v.client_type, name: v.name, identifier: v.identifier, ...optional })
    },
    onSuccess: (saved) => {
      qc.invalidateQueries({ queryKey: ['clients'] })
      qc.invalidateQueries({ queryKey: ['client', saved.id] })
      notifySuccess(isEdit ? t('common.saved') : t('common.created'))
      form.reset()
      onSaved?.(saved)
      onClose()
    },
    onError: (err) => handleError(err, form),
  })

  const company = form.values.client_type === 'company'

  return (
    <Modal opened={opened} onClose={onClose} title={isEdit ? t('clients.edit') : t('clients.new')} size="lg">
      <form onSubmit={form.onSubmit((v) => mutation.mutate(v))}>
        <Stack>
          {!isEdit && (
            <div>
              <Text size="sm" fw={500} mb={4}>
                {t('clients.type')}
              </Text>
              <SegmentedControl
                fullWidth
                data={[
                  { value: 'individual', label: t('clientType.individual') },
                  { value: 'company', label: t('clientType.company') },
                ]}
                {...form.getInputProps('client_type')}
              />
            </div>
          )}
          <TextInput
            label={company ? t('clients.nameCompany') : t('clients.name')}
            required
            data-autofocus
            {...form.getInputProps('name')}
          />
          <TextInput
            label={company ? t('clients.identifierCompany') : t('clients.identifier')}
            description={t('clients.identifierHelp')}
            required={!isEdit}
            disabled={isEdit}
            {...form.getInputProps('identifier')}
          />
          <Group grow align="flex-start">
            <TextInput label={t('clients.email')} type="email" {...form.getInputProps('email')} />
            <TextInput label={t('clients.phone')} {...form.getInputProps('phone')} />
          </Group>
          <TextInput label={t('clients.address')} {...form.getInputProps('address')} />
          <Group justify="flex-end" mt="sm">
            <Button variant="default" onClick={onClose}>
              {t('common.cancel')}
            </Button>
            <Button type="submit" loading={mutation.isPending}>
              {t('common.save')}
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}
