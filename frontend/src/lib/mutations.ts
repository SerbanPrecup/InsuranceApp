import type { UseFormReturnType } from '@mantine/form'
import { useMutation } from '@tanstack/react-query'
import { notifications } from '@mantine/notifications'
import { useTranslation } from 'react-i18next'
import { ApiError } from '../api/client'
import { errorMessage } from './errors'

/**
 * Shows API errors to the user: field errors go next to the matching inputs,
 * everything else becomes a red toast.
 */
export function useApiErrorHandler() {
  const { t } = useTranslation()

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return (err: unknown, form?: UseFormReturnType<any>) => {
    if (err instanceof ApiError && form && Object.keys(err.fieldErrors).length) {
      const known = Object.entries(err.fieldErrors).filter(([k]) => k in form.getValues())
      if (known.length) {
        form.setErrors(Object.fromEntries(known))
        notifications.show({ color: 'red', title: t('errors.title'), message: t('errors.validation') })
        return
      }
    }
    notifications.show({ color: 'red', title: t('errors.title'), message: errorMessage(err, t) })
  }
}

export function notifySuccess(message: string) {
  notifications.show({ color: 'green', message })
}

/**
 * Create-or-update mutation for a form: on success shows "saved"/"created" and calls
 * `onSaved`; on failure routes the API errors to the form fields.
 */
export function useSaveMutation<TValues, TResult>({
  form,
  isEdit,
  save,
  onSaved,
}: {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  form: UseFormReturnType<any>
  isEdit: boolean
  save: (values: TValues) => Promise<TResult>
  onSaved: (result: TResult) => void
}) {
  const { t } = useTranslation()
  const handleError = useApiErrorHandler()
  return useMutation({
    mutationFn: save,
    onSuccess: (result) => {
      notifySuccess(t(isEdit ? 'common.saved' : 'common.created'))
      onSaved(result)
    },
    onError: (e) => handleError(e, form),
  })
}
